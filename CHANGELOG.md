# Changelog

All notable changes to the SAES umbrella repository (desktop packaging, orchestration, and multi-platform releases) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [Released]

## [1.8.3] — 2026-12-16 (@rorro6787)

### Changed

- Renamed umbrella repository references, full-source release archives (`saes-studio-<tag>-full-source.tar.gz`), Zenodo publisher metadata, `CITATION.cff`, badges, and Cloud Run documentation from `saes-bundle` to `saes-studio`.

### Updated Repositories
- **saes**: `2.6.2` → `2.6.3`
- **saes-ai**: `0.10.2` → `0.10.3`
- **saes-ui**: `0.11.2` → `0.11.3`
- **saes-plugins**: `1.4.2` → `1.4.3`

## [1.8.2] — 2026-12-15 (@rorro6787)

### Fixed

- Aligned `saes.plugins.pareto` with jMetal conventions across `saes`, `saes-ai`, `saes-ui`, and `saes-plugins`: added automatic dimensional reference front matching (`<instance>.<m>D`, e.g., `DTLZ1.3D.csv` → `DTLZ1`) without polluting loaded instances from shared `referenceFronts/` folders, switched default indicator normalization (`normalize=True`) to use reference-front ideal/nadir bounds, and added an optional `normalize=False` toggle across the Python API, REST endpoints, AI assistant tool, and SAES Studio UI for raw unnormalized indicator computation.

### Updated Repositories
- **saes**: `2.6.1` → `2.6.2`
- **saes-ai**: `0.10.1` → `0.10.2`
- **saes-ui**: `0.11.1` → `0.11.2`
- **saes-plugins**: `1.4.1` → `1.4.2`

## [1.8.1] — 2026-12-11 (@rorro6787)

### Fixed

- Fixed Dolan–Moré performance profile ratio discontinuity at zero (`saes.stats.profiles`), unified normalized hypervolume and IGD+ scales in `saes.plugins.pareto`, corrected Nadeau & Bengio cross-validation correlation `rho = 1/k` documentation and presets across `saes`, `saes-ai`, `saes-ui`, and `saes-plugins`, added correlated paired TOST (`rho`) support, removed the deprecated `baseUrl` option from `saes-ui/tsconfig.json`, and updated `CITATION.cff` author metadata.

### Updated Repositories
- **saes**: `2.6.0` → `2.6.1`
- **saes-ai**: `0.10.0` → `0.10.1`
- **saes-ui**: `0.11.0` → `0.11.1`
- **saes-plugins**: `1.4.0` → `1.4.1`

## [1.8.0] — 2026-12-09 (@rorro6787)

### Added

- Added end-to-end Apache Parquet (`.parquet`/`.pq`) dataset support across the ecosystem: `saes.io.ParquetReader`, `AnalysisPipeline.load_parquet()`, automatic CSV/Parquet detection in `saes.load()`, optional `saes[parquet]` (`pyarrow>=15.0.0`) extra, native Parquet workspace storage and REST endpoints in `saes`, Parquet upload support in `saes-ui` (Web & Tauri Desktop), Parquet dataset support in `saes-ai`, and synchronized documentation & `saes-plugins` skills.

### Fixed

- Updated `saes-ui` (`StatsTable.tsx`) so `Page Orientation` (`Landscape` / `Portrait`) button labels truncate cleanly with ellipsis (`...`) and hover tooltips instead of overflowing in the PDF export modal.

### Updated Repositories
- **saes**: `2.5.2` → `2.6.0`
- **saes-ai**: `0.8.0` → `0.10.0`
- **saes-ui**: `0.10.0` → `0.11.0`
- **saes-plugins**: `1.3.0` → `1.4.0`

## [1.7.0] — 2026-12-08 (@rorro6787)

### Added

- Added `make start-no-ai` target in the umbrella `Makefile` to launch the local dev stack (`saes`, `saes-ai`, `saes-ui`) with `SAES_AI_ENABLED=false` (chatbot disabled mode).
- Updated `saes-ui` submodule to keep the AI Chatbot launcher button visible when disabled in a deployment (`mode: 'disabled'`), displaying an informative deployment notice with direct links to install the SAES Desktop App and read the SAES Documentation, plus a `Guide & Tutorial` CTA button in the `DatasetHub` Quick Start hero.

### Fixed

- Updated `saes` submodule (`saes.plugins.pareto.plots`) to apply `bold_mode="all"` tick font weights in interactive 2D/3D Plotly Pareto plots and tick visibility/bolding in static 3D Matplotlib exports.
- Updated `saes-ui` submodule (`ChartWorkbench.tsx`, `ParetoWorkspace.tsx`, `GuideVisuals.tsx`) so all visible visualization customization controls (`Legend`, `X Labels`, `Labels`, `Bold`, `Paper Format`, `Width`/`Height`) work end-to-end across every chart type, non-applicable controls are hidden per chart type, and Analysis Workflow step connectors no longer cross through step numbers.

### Updated Repositories

- **saes**: `2.5.1` → `2.5.2`
- **saes-ui**: `0.9.2` → `0.10.0`

## [1.6.0] — 2026-12-05 (@rorro6787)

### Added

- Updated `saes` submodule with thread-safe, multi-user-safe server-side bounded LRU caching (`saes.server.cache.ServerResultCache`) for parsed datasets and computed statistical REST endpoints with automatic file-fingerprint invalidation.

### Fixed

- Updated `saes-ui` submodule with full in-memory workspace response caching, lazy-mounted persistent visited tabs in `VisualizeWorkspace`, toolbar overflow fixes for long metric names in `PerformanceProfilesWorkspace` and `PowerAnalysisWorkspace`, and consistent `SelectDropdown` controls in `ParetoWorkspace` EAF Diff.

### Updated Repositories

- **saes**: `2.4.2` → `2.5.1`
- **saes-ui**: `0.9.1` → `0.9.2`

## [1.5.1] — 2026-12-05 (@rorro6787)

### Added

- Added automated Zenodo release publishing (`scripts/publish_zenodo.py` and the `publish-zenodo` job in `.github/workflows/release-stamp.yml`), triggered only when a merged PR has the `publish-zenodo` label (or `publish_zenodo: true` in `workflow_dispatch`). It preserves inherited Zenodo metadata under Concept DOI `10.5281/zenodo.15683419`, versions the record using `saes/version.txt`, uploads the full-source tarball + `.sha256`, and dynamically composes the HTML description from `saes/description.md` plus current release highlights and ecosystem versions.

### Fixed

- Updated `saes-ui` submodule to remove duplicate guide/tutorial navigation buttons from `DatasetHub` and `ParetoHub`, keeping the single context-aware `Guide & Tutorial` button in the global header.

### Updated Repositories

- **saes**: `2.4.1` → `2.4.2`
- **saes-ui**: `0.9.0` → `0.9.1`

## [1.5.0] — 2026-12-04 (@rorro6787)

### Added

- Added one-command Google Cloud Run build and redeploy automation script (`deploy/cloudrun/deploy.sh`), `.gcloudignore` packaging optimization, and `Makefile` Cloud Run orchestration targets supporting both managed-AI (`--ai`) and zero-chatbot (`--no-ai`) deployments.

### Changed

- Updated Google Cloud Run multi-container manifests (`deploy/cloudrun/service.yaml`, `deploy/cloudrun/service-ai.yaml`) and documentation (`deploy/cloudrun/README.md`).

### Updated Repositories

- **saes**: `2.4.0` → `2.4.1`
- **saes-ui**: `0.8.0` → `0.9.0`

## [1.4.0] — 2026-12-04 (@rorro6787)

### Added

- Added opt-in public multi-user web production deployment stack (`docker-compose.web.yml`, `deploy/web/nginx.conf.template`, `deploy/web/Dockerfile.web`, `deploy/web/Dockerfile.saes-ai`, `deploy/web/.env.web.example`, `deploy/web/README.md`) with single-origin Nginx reverse proxying (`/`, `/api/`, `/ai/`), unbuffered NDJSON streaming, upload/timeout limits, IP rate limiting, configurable Uvicorn workers and BLAS thread caps, and both no-chatbot and `--profile ai` managed-chatbot variants.
- Added `make docker-web-up`, `make docker-web-ai-up`, and `make docker-web-down` orchestration targets in `Makefile`.
- Added Google Cloud Run multi-container deployment manifests and Cloud Build pipeline (`deploy/cloudrun/cloudbuild.yaml`, `deploy/cloudrun/service.yaml`, `deploy/cloudrun/service-ai.yaml`, `deploy/cloudrun/README.md`) reusing the same configurable Nginx/API/AI images.

### Updated Repositories

- **saes**: `2.3.0` → `2.4.0`
- **saes-ai**: `0.7.0` → `0.8.0`
- **saes-ui**: `0.7.0` → `0.8.0`

## [1.3.0] — 2026-12-03 (@rorro6787)

### Added

- Added `scripts/build_source_archive.py` and wired GitHub Release workflows (`desktop-build.yml` and `release-stamp.yml`) to automatically attach a self-contained `saes-bundle-vX.Y.Z-full-source.tar.gz` archive (with all Git submodules populated and stamped release metadata) plus its `.sha256` checksum for direct Zenodo archival.

### Changed

- Updated `CITATION.cff` to use the permanent Zenodo Concept DOI (`10.5281/zenodo.15683419`) so automated releases always resolve to the latest Zenodo snapshot without stale version-specific DOIs.

### Updated Repositories

- **saes**: `2.2.0` → `2.3.0`
- **saes-ai**: `0.6.0` → `0.7.0`
- **saes-ui**: `0.6.0` → `0.7.0`
- **saes-plugins**: `1.1.0` → `1.3.0`

## [1.2.0] — 2026-12-02 (@rorro6787)

### Added

- Added umbrella `CITATION.cff` (CFF 1.2.0) covering the full SAES ecosystem and wired `scripts/release_stamp.js` to keep `CITATION.cff` `version` and `date-released` automatically synchronized on every release.
- Added headless reproducibility entrypoint `examples/smoke_test.sh` delegating to the deterministic SAES case-study verification suite.
- Wired `saes-ui` unit tests into the umbrella `make test` target.

### Changed

- Unified `src-tauri/Cargo.toml` license metadata to `GPL-3.0-or-later` matching the workspace `LICENSE`.
- Updated `README.md` and workspace architecture rules to accurately position `saes-ai` as the conversational assistant backend for `saes-ui` (without an MCP server) and `saes-plugins` as the dedicated agentic coding skills repository.
- Added Zenodo Version DOI (`10.5281/zenodo.24781015`), Concept DOI (`10.5281/zenodo.15683419`), and author ORCIDs to `CITATION.cff`, and added the Zenodo DOI badge to `README.md`.

### Updated Repositories

- **saes**: `2.1.1` → `2.2.0`
- **saes-ai**: `0.5.0` → `0.6.0`
- **saes-ui**: `0.5.0` → `0.6.0`
- **saes-plugins**: `1.1.0` (updated to `970dafb`)

## [1.1.1] — 2026-11-27 (@rorro6787)

### Changed

- Updated `saes` submodule pointer to the unified `saes-suite/saes` repository history and latest security-patched release.

### Updated Repositories

- **saes**: `2.1.1` (updated to `26cdb5a`)

## [1.1.0] — 2026-11-27 (@rorro6787)

### Added

- Bundled PEP entry-point metadata (`--copy-metadata saes`) and `saes.plugins` submodules in `packaging/build_backend.py` so frozen PyInstaller desktop sidecar builds automatically discover and mount the built-in `saes.plugins.pareto` plugin (and any installed SAES Python plugins) alongside the updated `saes`, `saes-ai`, `saes-ui`, and `saes-plugins` releases.

### Updated Repositories

- **saes**: `2.0.0` → `2.1.0`
- **saes-ai**: `0.4.1` → `0.5.0`
- **saes-ui**: `0.4.1` → `0.5.0`
- **saes-plugins**: `1.0.0` → `1.1.0`

## [1.0.1] — 2026-11-24 (@rorro6787)

### Changed

- Updated `.github/workflows/release-stamp.yml` (`commit-and-push`) to authenticate via the `saes-release-bot` GitHub App (`actions/create-github-app-token@v1`) for protected `main` rulesets, and ignored local `*.pem` / `app-id.txt` files in `.gitignore`.

### Added

- Added `make docker` target (`docker compose up -d`) to launch cached Docker images without triggering remote Git rebuilds, keeping `make docker-up` for full `--build` rebuilds.

### Fixed

- Configured `SAES_IN_DOCKER=1` and `OLLAMA_HOST=http://host.docker.internal:11434` on the `saes-ai` service in `docker-compose.yml` so containerized deployments automatically detect host Ollama models without manual URL changes in UI settings.

### Updated Repositories

- **saes-ai**: `0.4.0` → `0.4.1`

## [1.0.0] — 2026-11-24 (@rorro6787)

### Changed

- **Breaking**: Consolidated core submodule and package references from `saesV2` to canonical **`saes`** (`https://github.com/saes-suite/saes.git`, PyPI `saes[all]`, Docker service `saes`, PyInstaller sidecar, `Makefile`, `scripts/release_stamp.js`, and workspace rules).

### Added

- Root `Makefile` documentation targets (`start-docs`, `docs-serve`, `docs`, `docs-preview`) to build and preview the `saes` Material for MkDocs GitHub Pages site locally (`:8000`).
- Updated umbrella `README.md` with GitHub Pages documentation link, `saes-plugins/` architecture entry, and local documentation preview commands.

### Fixed

- Updated `packaging/build_backend.py` PyInstaller spec by removing obsolete `--collect-all tabulate` and adding explicit `statsmodels` submodules/hidden imports (`statsmodels.stats`, `statsmodels.distributions`) required by `saes` desktop sidecar builds.

### Updated Repositories

- **saes**: `2.0.0` (added)
- **saes-ai**: `0.3.2` → `0.4.0`
- **saes-ui**: `0.3.3` → `0.4.1`
- **saes-plugins**: `0.2.1` → `1.0.0`

## [0.5.0] — 2026-11-20 (@rorro6787)

### Added

- Root `docker-compose.yml` orchestrating `saes-v2` (from PyPI `saesV2[all]`), `saes-ai`, and `saes-ui` with a shared `saes_datasets` volume (`SAES_DATASETS_DIR`) and healthchecks.
- Automatic `docker-compose.yml` tag/version synchronization in `scripts/release_stamp.js` and `.github/workflows/release-stamp.yml`.
- Docker Compose deployment instructions in `README.md`.

### Updated Repositories

- **saes-ai**: `0.3.1` → `0.3.2`
- **saes-ui**: `0.3.1` → `0.3.3`
- **saes-plugins**: `0.2.0` → `0.2.1`

## [0.4.0] — 2026-11-20 (@rorro6787)

- No updates for this version

## [0.3.0] — 2026-11-19 (@rorro6787)

- No updates for this version

## [0.2.0] — 2026-11-18 (@rorro6787)

### Added

- Umbrella Tauri v2 desktop wrapper (`src-tauri/`) bundling the `saes-ui` frontend together with a unified Python backend sidecar (`saes-backend`) containing both `saesV2` (`:8060`) and `saes-ai` (`:8070`).
- PyInstaller sidecar packager (`packaging/backend_entry.py`, `packaging/build_backend.py`) for Windows, Linux, and macOS (Apple Silicon & Intel).
- Umbrella versioning (`version.txt`, `CHANGELOG.md`, `scripts/release_stamp.js`) and `Makefile` targets (`build-backend`, `build-desktop`, `release-stamp`, `release-dry-run`, `version`, `branch`).
- GitHub Actions workflows for CI (`.github/workflows/ci.yml`), automated changelog/version stamping on PR merge (`.github/workflows/release-stamp.yml`), and multi-platform desktop executable builds on every commit to `main` and `v*` tags (`.github/workflows/desktop-build.yml`).
