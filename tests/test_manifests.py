"""Tests for Frame Nav manifest, HACS metadata, and translation schemas."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "frame_nav"


def test_hacs_json() -> None:
    """Verify required HACS metadata."""
    data = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert data["name"] == "Frame Nav"
    assert data["content_in_root"] is False


def test_manifest_json_hassfest_order() -> None:
    """Verify manifest.json has required fields and hassfest key ordering."""
    data = json.loads((COMP / "manifest.json").read_text(encoding="utf-8"))
    keys = list(data.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert data["domain"] == "frame_nav"
    assert data["config_flow"] is True
    assert data["iot_class"] == "local_polling"
    assert data["requirements"] == []
    assert (COMP / "brand" / "icon.png").is_file()


def test_strings_and_translations_match() -> None:
    """Verify strings.json and translations/en.json match."""
    strings = json.loads((COMP / "strings.json").read_text(encoding="utf-8"))
    en = json.loads((COMP / "translations" / "en.json").read_text(encoding="utf-8"))
    assert strings == en
    assert set(strings["config"]["error"]) == {"cannot_connect", "invalid_response", "unknown"}
    assert "already_configured" in strings["config"]["abort"]


def test_release_please_version_sync() -> None:
    """Verify release-please config, manifest, version.txt, and HA manifest stay aligned."""
    rp_config = json.loads((ROOT / "release-please-config.json").read_text(encoding="utf-8"))
    rp_manifest = json.loads((ROOT / ".release-please-manifest.json").read_text(encoding="utf-8"))
    ha_manifest = json.loads((COMP / "manifest.json").read_text(encoding="utf-8"))
    version_txt = (ROOT / "version.txt").read_text(encoding="utf-8").strip()

    assert rp_manifest["."] == ha_manifest["version"] == version_txt
    pkg = rp_config["packages"]["."]
    assert pkg["release-type"] == "simple"
    assert {
        "type": "json",
        "path": "custom_components/frame_nav/manifest.json",
        "jsonpath": "$.version",
    } in pkg["extra-files"]
