# Deploying SAES on Google Cloud Run (Google Developer Program)

This guide deploys SAES in multi-user web mode on **Google Cloud Run** using the exact same containers as [`docker-compose.web.yml`](../../docker-compose.web.yml), with automatic managed HTTPS, scale-to-zero pricing, and Secret Manager integration.

## Prerequisites

1. A Google Cloud project linked to your Cloud Billing account (with your Google Developer Program monthly credits active).
2. [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install) logged in:

```bash
export PROJECT_ID="your-gcp-project-id"
export REGION="europe-west1"   # or us-central1
export REPO="saes"

gcloud config set project "$PROJECT_ID"
```

---

## 1. Enable APIs & Create Artifact Registry (one-time)

```bash
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com

gcloud artifacts repositories create "$REPO" \
  --repository-format=docker \
  --location="$REGION" \
  --description="SAES web containers"
```

---

## 2. Store Secrets in Secret Manager (one-time)

Create the shared HMAC session signing secret:

```bash
openssl rand -hex 32 | tr -d '\n' | gcloud secrets create saes-session-secret --data-file=-
```

*(Only if deploying Variant B with the managed Gemini chatbot)* — store your Gemini API key:

```bash
printf '%s' "YOUR_GEMINI_API_KEY" | gcloud secrets create saes-gemini-api-key --data-file=-
```

Grant the default Cloud Run runtime service account access to read those secrets:

```bash
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

gcloud secrets add-iam-policy-binding saes-session-secret \
  --member="serviceAccount:${SA}" \
  --role="roles/secretmanager.secretAccessor"

# Only needed for Variant B (managed chatbot):
gcloud secrets add-iam-policy-binding saes-gemini-api-key \
  --member="serviceAccount:${SA}" \
  --role="roles/secretmanager.secretAccessor"
```

---

## 3. Build & Push Images via Cloud Build

From the root of `saes-studio` (no local Docker daemon required):

```bash
gcloud builds submit \
  --config deploy/cloudrun/cloudbuild.yaml \
  --substitutions="_REGION=${REGION},_REPO=${REPO},_TAG=latest" .
```

---

## 4. Deploy to Cloud Run

### Variant A — Core Workbench Without Chatbot (lowest cost)

```bash
sed "s|__REGION__|${REGION}|g; s|__PROJECT_ID__|${PROJECT_ID}|g; s|__REPO__|${REPO}|g; s|__TAG__|latest|g" \
  deploy/cloudrun/service.yaml | gcloud run services replace - --region "$REGION"

gcloud run services add-iam-policy-binding saes-web \
  --region="$REGION" \
  --member="allUsers" \
  --role="roles/run.invoker"
```

### Variant B — Core Workbench + Managed Gemini Chatbot

```bash
sed "s|__REGION__|${REGION}|g; s|__PROJECT_ID__|${PROJECT_ID}|g; s|__REPO__|${REPO}|g; s|__TAG__|latest|g" \
  deploy/cloudrun/service-ai.yaml | gcloud run services replace - --region "$REGION"

gcloud run services add-iam-policy-binding saes-web \
  --region="$REGION" \
  --member="allUsers" \
  --role="roles/run.invoker"
```

Get your live HTTPS URL:

```bash
gcloud run services describe saes-web --region="$REGION" --format='value(status.url)'
```

### Automated Redeploy Script

For subsequent updates, use [`deploy/cloudrun/deploy.sh`](deploy.sh) (uses a unique git-SHA + timestamp image tag so Cloud Run always rolls a fresh revision, then verifies `/api/health` and `/ai/api/v1/chat/status`):

```bash
./deploy/cloudrun/deploy.sh --sync          # git pull + submodules + build + deploy with chatbot
./deploy/cloudrun/deploy.sh --no-ai         # deploy without chatbot
./deploy/cloudrun/deploy.sh --skip-build    # re-apply YAML changes without rebuilding images
./deploy/cloudrun/undeploy.sh               # delete Cloud Run service (keeps secrets & Artifact Registry)
# or from repo root: make deploy-cloudrun / make deploy-cloudrun-no-ai / make undeploy-cloudrun
```

---

## 5. Optional: Custom Domain & Persistent Sessions (GCS FUSE)

- **Custom domain & TLS**: No changes in SAES are required. Run `gcloud beta run domain-mappings create --service saes-web --domain saes.yourdomain.org --region "$REGION"` (or place Cloudflare in front) — TLS certificates are provisioned and renewed automatically.
- **Persistent 24h sessions across scale-to-zero**: Create a GCS bucket (`gcloud storage buckets create gs://${PROJECT_ID}-saes-sessions --location="$REGION"`), grant `roles/storage.objectAdmin` on that bucket to `${SA}`, and uncomment the `gcsfuse.run.googleapis.com` volume block in `service.yaml` / `service-ai.yaml`.
- **Budget safety**: Set a monthly budget alert (e.g. `$8`) in *Google Cloud Console → Billing → Budgets & alerts*.
