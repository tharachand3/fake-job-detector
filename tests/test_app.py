"""Checks that the page meets what Android needs to install it as an app."""
import json
import mimetypes
import struct
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import WEB, app, cache_header

PUBLIC = Path(__file__).resolve().parent.parent / "web/public"
MANIFEST = json.loads((PUBLIC / "manifest.webmanifest").read_text())


def png_size(path):
    # A PNG file keeps its width and height at bytes 16 to 24.
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    return struct.unpack(">II", data[16:24])


def test_manifest_has_what_chrome_needs_to_offer_install():
    assert MANIFEST["name"] and MANIFEST["short_name"]
    assert len(MANIFEST["short_name"]) <= 12, "longer names get cut under the home screen icon"
    assert MANIFEST["start_url"].startswith("/")
    assert MANIFEST["display"] in ("standalone", "fullscreen", "minimal-ui")
    sizes = {icon["sizes"] for icon in MANIFEST["icons"]}
    assert {"192x192", "512x512"} <= sizes


@pytest.mark.parametrize("icon", MANIFEST["icons"], ids=lambda icon: icon["src"])
def test_every_icon_exists_at_the_size_it_claims(icon):
    width, height = (int(n) for n in icon["sizes"].split("x"))
    assert png_size(PUBLIC / icon["src"].lstrip("/")) == (width, height)


def test_a_maskable_icon_lets_android_shape_it():
    assert any(icon.get("purpose") == "maskable" for icon in MANIFEST["icons"])


def test_the_installed_app_turns_with_the_phone():
    # Some people have their phone fixed sideways, for example on a wheelchair.
    assert "orientation" not in MANIFEST


def test_the_app_appears_in_the_share_menu_for_text():
    target = MANIFEST["share_target"]
    assert target["method"] == "GET"
    assert target["params"]["text"] == "text"


def test_manifest_is_served_with_its_own_type():
    assert mimetypes.guess_type("manifest.webmanifest")[0] == "application/manifest+json"


@pytest.mark.parametrize("path", ["/", "/sw.js", "/manifest.webmanifest"])
def test_files_with_fixed_names_are_always_checked_for_a_new_version(path):
    assert cache_header(path) == "no-cache"


def test_built_files_with_a_hash_in_their_name_are_kept():
    assert "immutable" in cache_header("/assets/index-CY-4s9J3.js")
    assert cache_header("/api/check") is None


@pytest.mark.skipif(not (WEB / "index.html").exists(), reason="build the page first: npm run build in web/")
def test_the_server_sends_the_built_page_with_the_right_headers():
    client = TestClient(app)
    for path, kind in [("/", "text/html"), ("/sw.js", "text/javascript"), ("/manifest.webmanifest", "application/manifest+json")]:
        response = client.get(path)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(kind)
        assert response.headers["cache-control"] == "no-cache"
    script = next((WEB / "assets").glob("*.js"))
    assert "immutable" in client.get(f"/assets/{script.name}").headers["cache-control"]
