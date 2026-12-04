#!/usr/bin/env bash
# One-command build & redeploy script for SAES on Google Cloud Run.
#
# Usage:
#   ./deploy/cloudrun/deploy.sh                 # Build & deploy WITH managed Gemini chatbot (default)
#   ./deploy/cloudrun/deploy.sh --no-ai         # Build & deploy WITHOUT chatbot
#   ./deploy/cloudrun/deploy.sh --sync          # git pull + submodule update before building
#   ./deploy/cloudrun/deploy.sh --skip-build    # Re-apply Cloud Run YAML without rebuilding images
#
# Optional environment overrides:
#   PROJECT_ID (defaults to active `gcloud config get-value project`)
#   REGION     (default: europe-west1)
#   REPO       (default: saes)
#   SERVICE    (default: saes-web)
#   TAG        (default: git short SHA + timestamp, ensuring Cloud Run rolls a fresh revision)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${ROOT_DIR}"

WITH_AI=true
SYNC_GIT=false
SKIP_BUILD=false

for arg in "$@"; do
  case "$arg" in
    --ai)         WITH_AI=true ;;
    --no-ai)      WITH_AI=false ;;
    --sync)       SYNC_GIT=true ;;
    --skip-build) SKIP_BUILD=true ;;
    -h|--help)
      sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown option: $arg (use --help)" >&2
      exit 1
      ;;
  esac
done

if ! command -v gcloud >/dev/null 2>&1; then
  echo "Error: gcloud CLI is not installed or not on PATH." >&2
  exit 1
fi

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || true)}"
REGION="${REGION:-europe-west1}"
REPO="${REPO:-saes}"
SERVICE="${SERVICE:-saes-web}"

if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  echo "Error: PROJECT_ID is not set. Run 'gcloud config set project YOUR_PROJECT_ID' or export PROJECT_ID." >&2
  exit 1
fi

if [[ "${SYNC_GIT}" == "true" ]]; then
  echo "🔄 Syncing git repository and submodules..."
  git pull --ff-only
  git submodule update --init --recursive
fi

if [[ -z "${TAG:-}" ]]; then
  if [[ "${SKIP_BUILD}" == "true" ]]; then
    CURRENT_IMG="$(gcloud run services describe "${SERVICE}" --project "${PROJECT_ID}" --region "${REGION}" --format='value(spec.template.spec.containers[0].image)' 2>/dev/null || true)"
    TAG="${CURRENT_IMG##*:}"
    TAG="${TAG:-latest}"
  else
    GIT_SHA="$(git rev-parse --short HEAD 2>/dev/null || echo "manual")"
    TAG="${GIT_SHA}-$(date -u +%Y%m%d%H%M%S)"
  fi
fi

MANIFEST="${SCRIPT_DIR}/service-ai.yaml"
MODE_LABEL="with managed chatbot (service-ai.yaml)"
if [[ "${WITH_AI}" == "false" ]]; then
  MANIFEST="${SCRIPT_DIR}/service.yaml"
  MODE_LABEL="without chatbot (service.yaml)"
fi

echo "🚀 Deploying SAES to Google Cloud Run"
echo "   Project:  ${PROJECT_ID}"
echo "   Region:   ${REGION}"
echo "   Service:  ${SERVICE}"
echo "   Mode:     ${MODE_LABEL}"
echo "   Tag:      ${TAG}"
echo ""

if [[ "${SKIP_BUILD}" == "false" ]]; then
  echo "🏗️  Building and pushing container images via Cloud Build..."
  gcloud builds submit \
    --project "${PROJECT_ID}" \
    --config deploy/cloudrun/cloudbuild.yaml \
    --substitutions="_REGION=${REGION},_REPO=${REPO},_TAG=${TAG}" \
    .
  echo ""
fi

echo "☁️  Updating Cloud Run service [${SERVICE}]..."
sed \
  -e "s|__REGION__|${REGION}|g" \
  -e "s|__PROJECT_ID__|${PROJECT_ID}|g" \
  -e "s|__REPO__|${REPO}|g" \
  -e "s|__TAG__|${TAG}|g" \
  "${MANIFEST}" \
  | gcloud run services replace - --project "${PROJECT_ID}" --region "${REGION}"

echo "🔓 Ensuring public HTTPS access..."
gcloud run services add-iam-policy-binding "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --member="allUsers" \
  --role="roles/run.invoker" \
  --quiet >/dev/null

URL="$(gcloud run services describe "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --format='value(status.url)')"

echo ""
echo "✅ Deployment complete!"
echo "   URL: ${URL}"
echo ""
echo "🩺 Verifying live endpoints..."
echo -n "   /api/health:          "
curl -fsS "${URL}/api/health" && echo ""
echo -n "   /ai/api/v1/chat/status: "
curl -fsS "${URL}/ai/api/v1/chat/status" && echo ""
