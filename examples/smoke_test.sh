#!/usr/bin/env bash
# Umbrella headless reproducibility smoke test for the SAES ecosystem.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "${ROOT_DIR}/saes/examples/smoke_test.sh" "$@"
