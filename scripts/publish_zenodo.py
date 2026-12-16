#!/usr/bin/env python3
"""Publish a new version of SAES on Zenodo under the existing Concept DOI.

Preserves all inherited Zenodo metadata (title, authors, license, keywords,
communities, etc.) from the previous published version while updating:
  - ``version``: taken from ``saes/version.txt`` (e.g. ``v2.4.2``)
  - ``publication_date``: current UTC date (``YYYY-MM-DD``)
  - ``description``: dynamically composed from ``saes/description.md`` plus
    current ecosystem component versions and CHANGELOG release highlights.

Usage:
    ZENODO_TOKEN=... python3 scripts/publish_zenodo.py \
        --studio-version 1.9.0 \
        --archive /tmp/zenodo-dist/saes-studio-v1.9.0-full-source.tar.gz \
        --checksum /tmp/zenodo-dist/saes-studio-v1.9.0-full-source.tar.gz.sha256

    # Local preview without contacting Zenodo:
    python3 scripts/publish_zenodo.py --studio-version 1.9.0 --dry-run
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_CONCEPT_ID = "15683419"
DEFAULT_API_BASE = "https://zenodo.org/api"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def read_version(path: pathlib.Path) -> str | None:
    """Read a clean semver string from a version.txt file."""
    if not path.is_file():
        return None
    raw = path.read_text(encoding="utf-8").strip().replace("-SNAPSHOT", "")
    return raw or None


def extract_changelog_section(changelog_path: pathlib.Path, version: str) -> str:
    """Extract the markdown body for a specific ``## [X.Y.Z]`` section."""
    if not changelog_path.is_file() or not version:
        return ""
    text = changelog_path.read_text(encoding="utf-8")
    clean = version.lstrip("v")
    pattern = re.compile(
        rf"^## \[{re.escape(clean)}\][^\n]*\n(.*?)(?=^## \[|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(text)
    if match:
        return match.group(1).strip()

    # Fallback: check Unreleased section (useful in --dry-run before stamping)
    unreleased = re.search(
        r"^## \[Unreleased\]\s*\n(.*?)(?=^## \[|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return unreleased.group(1).strip() if unreleased else ""


def _inline_md_to_html(text: str) -> str:
    """Convert inline Markdown (links, bold, inline code) to Zenodo-safe HTML."""
    escaped = html.escape(text, quote=False)

    # Inline code: `code`
    code_tokens: list[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        code_tokens.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    escaped = re.sub(r"`([^`]+)`", _stash_code, escaped)

    # Markdown links: [label](url)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2">\1</a>',
        escaped,
    )

    # Bare URLs not already inside an href attribute
    escaped = re.sub(
        r'(?<!href=")(https?://[^\s<)]+)',
        r'<a href="\1">\1</a>',
        escaped,
    )

    # Bold: **text**
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)

    # Italic: *text*
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)

    # Restore stashed code spans
    for idx, token in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", token)

    return escaped


def markdown_to_html(md_text: str) -> str:
    """Convert simple Markdown (headings, paragraphs, bullet lists) to HTML."""
    lines = md_text.splitlines()
    blocks: list[str] = []
    paragraph_buf: list[str] = []
    list_buf: list[str] = []

    def flush_paragraph() -> None:
        if paragraph_buf:
            joined = " ".join(part.strip() for part in paragraph_buf)
            blocks.append(f"<p>{_inline_md_to_html(joined)}</p>")
            paragraph_buf.clear()

    def flush_list() -> None:
        if list_buf:
            items = "".join(f"<li>{_inline_md_to_html(item)}</li>" for item in list_buf)
            blocks.append(f"<ul>{items}</ul>")
            list_buf.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            flush_list()
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            flush_paragraph()
            flush_list()
            level = min(len(heading.group(1)) + 1, 4)  # H1 -> h2 on Zenodo
            blocks.append(f"<h{level}>{_inline_md_to_html(heading.group(2))}</h{level}>")
            continue

        bullet = re.match(r"^[-*]\s+(.*)$", stripped)
        if bullet:
            flush_paragraph()
            list_buf.append(bullet.group(1))
            continue

        flush_list()
        paragraph_buf.append(stripped)

    flush_paragraph()
    flush_list()
    return "\n".join(blocks)


def build_release_description_html(
    repo_root: pathlib.Path,
    saes_version: str,
    bundle_version: str,
    description_md_path: pathlib.Path,
) -> str:
    """Compose the full Zenodo HTML description from description.md + release notes."""
    if not description_md_path.is_file():
        raise FileNotFoundError(
            f"Base Zenodo description not found at {description_md_path}"
        )

    saes_clean = saes_version.lstrip("v")
    bundle_clean = bundle_version.lstrip("v")
    ui_clean = (read_version(repo_root / "saes-ui" / "version.txt") or "unknown").lstrip("v")
    ai_clean = (read_version(repo_root / "saes-ai" / "version.txt") or "unknown").lstrip("v")
    plugins_clean = (
        read_version(repo_root / "saes-plugins" / "version.txt") or "unknown"
    ).lstrip("v")

    base_md = description_md_path.read_text(encoding="utf-8").strip()
    replacements = {
        "{{SAES_STUDIO_VERSION}}": bundle_clean,
        "{{SAES_BUNDLE_VERSION}}": bundle_clean,
        "{{SAES_VERSION}}": saes_clean,
        "{{SAES_UI_VERSION}}": ui_clean,
        "{{SAES_AI_VERSION}}": ai_clean,
        "{{SAES_PLUGINS_VERSION}}": plugins_clean,
    }
    for placeholder, value in replacements.items():
        base_md = base_md.replace(placeholder, value)

    parts: list[str] = [markdown_to_html(base_md)]

    bundle_tag = f"v{bundle_clean}"
    saes_tag = f"v{saes_clean}"

    # Append release highlights dynamically from CHANGELOG.md
    saes_notes = extract_changelog_section(
        repo_root / "saes" / "CHANGELOG.md", saes_clean
    )
    bundle_notes = extract_changelog_section(
        repo_root / "CHANGELOG.md", bundle_clean
    )

    parts.append(
        f"<h3>Release Notes ({html.escape(saes_tag)} / Studio {html.escape(bundle_tag)})</h3>"
    )
    parts.append(
        f'<p>GitHub Release &amp; Desktop Installers: '
        f'<a href="https://github.com/saes-suite/saes-studio/releases/tag/{bundle_tag}">'
        f"https://github.com/saes-suite/saes-studio/releases/tag/{bundle_tag}</a></p>"
    )

    if bundle_notes:
        parts.append(markdown_to_html(bundle_notes))
    if saes_notes:
        parts.append(f"<h4>SAES Core ({html.escape(saes_tag)})</h4>")
        parts.append(markdown_to_html(saes_notes))

    return "\n".join(parts)


class ZenodoClient:
    """Minimal zero-dependency Zenodo REST API client."""

    def __init__(self, token: str, api_base: str = DEFAULT_API_BASE) -> None:
        self.token = token
        self.api_base = api_base.rstrip("/")

    def _request(
        self,
        method: str,
        url: str,
        *,
        json_body: dict[str, Any] | None = None,
        data: bytes | None = None,
        content_type: str | None = None,
    ) -> Any:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        payload: bytes | None = data
        if json_body is not None:
            payload = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif content_type:
            headers["Content-Type"] = content_type

        req = urllib.request.Request(url, data=payload, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                raw = resp.read()
                if not raw:
                    return {}
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"Zenodo API error {exc.code} on {method} {url}: {err_body}"
            ) from exc

    def resolve_latest_record_id(self, concept_id: str) -> str:
        """Resolve a Zenodo Concept ID to the latest published version's record ID."""
        record = self._request("GET", f"{self.api_base}/records/{concept_id}")
        latest_id = str(record["id"])
        return latest_id

    def create_new_version_draft(self, latest_record_id: str) -> dict[str, Any]:
        """Create a new version draft from the latest published record."""
        res = self._request(
            "POST",
            f"{self.api_base}/deposit/depositions/{latest_record_id}/actions/newversion",
        )
        draft_url = res["links"]["latest_draft"]
        return self._request("GET", draft_url)

    def clear_draft_files(self, draft: dict[str, Any]) -> None:
        """Delete inherited files from the draft before uploading new archives."""
        draft_id = draft["id"]
        for file_entry in draft.get("files", []):
            file_id = file_entry["id"]
            self._request(
                "DELETE",
                f"{self.api_base}/deposit/depositions/{draft_id}/files/{file_id}",
            )

    def upload_file(self, bucket_url: str, file_path: pathlib.Path) -> dict[str, Any]:
        """Upload a single file to the deposition's bucket."""
        encoded_name = urllib.parse.quote(file_path.name)
        target_url = f"{bucket_url.rstrip('/')}/{encoded_name}"
        content = file_path.read_bytes()
        return self._request(
            "PUT",
            target_url,
            data=content,
            content_type="application/octet-stream",
        )

    def update_metadata(
        self, draft_id: int | str, metadata: dict[str, Any]
    ) -> dict[str, Any]:
        """Update deposition metadata while preserving inherited fields."""
        return self._request(
            "PUT",
            f"{self.api_base}/deposit/depositions/{draft_id}",
            json_body={"metadata": metadata},
        )

    def publish(self, draft_id: int | str) -> dict[str, Any]:
        """Publish the draft deposition and mint its new version DOI."""
        return self._request(
            "POST",
            f"{self.api_base}/deposit/depositions/{draft_id}/actions/publish",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Publish a new SAES version to Zenodo under its Concept DOI."
    )
    parser.add_argument(
        "--concept-id",
        default=os.environ.get("ZENODO_CONCEPT_ID", DEFAULT_CONCEPT_ID),
        help=f"Zenodo Concept Record ID (default: {DEFAULT_CONCEPT_ID}).",
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("ZENODO_API_BASE", DEFAULT_API_BASE),
        help=f"Zenodo API base URL (default: {DEFAULT_API_BASE}).",
    )
    parser.add_argument(
        "--studio-version",
        "--bundle-version",
        dest="studio_version",
        default=None,
        help="SAES Studio umbrella release version (defaults to root version.txt).",
    )
    parser.add_argument(
        "--saes-version",
        default=None,
        help="SAES core version to set on Zenodo (defaults to saes/version.txt).",
    )
    parser.add_argument(
        "--description-file",
        type=pathlib.Path,
        default=REPO_ROOT / "saes" / "description.md",
        help="Path to the base Markdown description file (default: saes/description.md).",
    )
    parser.add_argument(
        "--archive",
        type=pathlib.Path,
        default=None,
        help="Path to the full-source .tar.gz archive to upload.",
    )
    parser.add_argument(
        "--checksum",
        type=pathlib.Path,
        default=None,
        help="Optional path to the .sha256 checksum file to upload.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved version and generated HTML description without calling Zenodo.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    bundle_version = (
        args.studio_version.lstrip("v")
        if args.studio_version
        else read_version(REPO_ROOT / "version.txt")
    )
    saes_version = (
        args.saes_version.lstrip("v")
        if args.saes_version
        else read_version(REPO_ROOT / "saes" / "version.txt")
    )

    if not bundle_version:
        raise RuntimeError("Could not determine saes-studio version.")
    if not saes_version:
        raise RuntimeError("Could not determine saes core version from saes/version.txt.")

    zenodo_version = f"v{saes_version}"
    pub_date = datetime.date.today().isoformat()
    description_html = build_release_description_html(
        repo_root=REPO_ROOT,
        saes_version=saes_version,
        bundle_version=bundle_version,
        description_md_path=args.description_file,
    )

    print("=== Zenodo Release Publisher ===")
    print(f"  Concept ID:       {args.concept_id}")
    print(f"  Zenodo Version:   {zenodo_version} (from saes/version.txt)")
    print(f"  Studio Version:   v{bundle_version}")
    print(f"  Publication Date: {pub_date}")

    if args.dry_run:
        print("\n--- Generated Zenodo HTML Description ---")
        print(description_html)
        print("\n[DRY RUN] No API calls were made.")
        return 0

    token = os.environ.get("ZENODO_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "ZENODO_TOKEN environment variable is required to publish to Zenodo."
        )

    files_to_upload: list[pathlib.Path] = []
    if args.archive:
        if not args.archive.is_file():
            raise FileNotFoundError(f"Archive not found: {args.archive}")
        files_to_upload.append(args.archive)
    else:
        raise RuntimeError("--archive is required when not running with --dry-run.")

    if args.checksum:
        if not args.checksum.is_file():
            raise FileNotFoundError(f"Checksum file not found: {args.checksum}")
        files_to_upload.append(args.checksum)

    client = ZenodoClient(token=token, api_base=args.api_base)

    latest_id = client.resolve_latest_record_id(args.concept_id)
    print(f"  Latest Record ID: {latest_id}")

    draft = client.create_new_version_draft(latest_id)
    draft_id = draft["id"]
    bucket_url = draft["links"]["bucket"]
    print(f"  New Draft ID:     {draft_id}")

    # Replace inherited files with the new release archives
    client.clear_draft_files(draft)
    for file_path in files_to_upload:
        print(f"  Uploading:        {file_path.name}")
        client.upload_file(bucket_url, file_path)

    # Preserve all inherited metadata; only update version, publication_date, and description
    metadata: dict[str, Any] = dict(draft.get("metadata", {}))
    metadata["version"] = zenodo_version
    metadata["publication_date"] = pub_date
    metadata["description"] = description_html

    client.update_metadata(draft_id, metadata)
    print("  Metadata updated (preserving inherited defaults).")

    published = client.publish(draft_id)
    new_doi = published.get("doi", "unknown")
    record_url = published.get("links", {}).get("record_html", "")
    print(f"\n✅ Published to Zenodo: {new_doi}")
    if record_url:
        print(f"   URL: {record_url}")

    github_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if github_summary:
        with open(github_summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Zenodo Release Published\n\n")
            fh.write(f"- **Version**: `{zenodo_version}` (studio `v{bundle_version}`)\n")
            fh.write(f"- **DOI**: `{new_doi}`\n")
            if record_url:
                fh.write(f"- **Record**: {record_url}\n")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
