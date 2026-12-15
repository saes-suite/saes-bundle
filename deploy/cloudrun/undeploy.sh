#!/usr/bin/env bash
# Tear down the SAES Google Cloud Run service so zero Cloud Run resources are
# consumed, while keeping APIs, Secret Manager secrets, and Artifact Registry
# intact for effortless redeployment via deploy.sh / `make deploy-cloudrun*`.
#
# Usage:
#   ./deploy/cloudrun/undeploy.sh
#
# Optional environment overrides:
#   PROJECT_ID (defaults to active `gcloud config get-value project`)
#   REGION     (default: europe-west1)
#   SERVICE    (default: saes-web)

set -euo pipefail

for arg in "$@"; do
  case "$arg" in
    -h|--help)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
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
SERVICE="${SERVICE:-saes-web}"

if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  echo "Error: PROJECT_ID is not set. Run 'gcloud config set project YOUR_PROJECT_ID' or export PROJECT_ID." >&2
  exit 1
fi

echo "🧹 Undeploying SAES from Google Cloud Run"
echo "   Project:  ${PROJECT_ID}"
echo "   Region:   ${REGION}"
echo "   Service:  ${SERVICE}"
echo ""

if ! gcloud run services describe "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" >/dev/null 2>&1; then
  echo "ℹ️  Cloud Run service [${SERVICE}] does not exist in ${REGION} (already undeployed)."
  exit 0
fi

gcloud run services delete "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --quiet

echo ""
echo "✅ Cloud Run service [${SERVICE}] deleted."
echo "   No Cloud Run instances or traffic will be served."
echo "   Secrets and Artifact Registry remain intact — redeploy anytime with:"
echo "     make deploy-cloudrun-no-ai   (or: make deploy-cloudrun)"
