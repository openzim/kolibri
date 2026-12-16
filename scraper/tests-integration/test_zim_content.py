import json
import os
from pathlib import Path
from typing import Any

import pytest
from zimscraperlib.zim import Archive

ZIM_FILE_PATH = Path(os.environ["ZIM_FILE_PATH"])

# libmagic reports either, depending on its version
JS_MIMETYPES = {"text/javascript", "application/javascript"}


@pytest.fixture(scope="module")
def zim_file_path() -> Path:
    return ZIM_FILE_PATH


@pytest.fixture(scope="module")
def zim_fh() -> Archive:
    return Archive(ZIM_FILE_PATH)


def get_json(zim_fh: Archive, path: str) -> Any:
    item = zim_fh.get_item(path)
    assert item.mimetype == "application/json"
    return json.loads(bytes(item.content))


@pytest.fixture(scope="module")
def root_topic(zim_fh: Archive) -> dict[str, Any]:
    root_slug = get_json(zim_fh, "channel.json")["rootSlug"]
    return get_json(zim_fh, f"topics/{root_slug}.json")


def test_is_file(zim_file_path: Path):
    """Ensure ZIM file exists"""
    assert zim_file_path.exists()
    assert zim_file_path.is_file()


def test_zim_main_page(zim_fh: Archive):
    """Ensure main page is a redirect to the zimui home page"""

    main_entry = zim_fh.main_entry
    assert main_entry.is_redirect
    assert main_entry.get_redirect_entry().path == "home"


def test_zim_metadata(zim_fh: Archive):
    """Ensure metadata passed on command line or defaulted is set"""

    assert zim_fh.get_text_metadata("Name") == "tests_en_kolibri"
    assert zim_fh.get_text_metadata("Title") == "Kolibri Test"
    assert zim_fh.get_text_metadata("Description") == "Test ZIM for Kolibri"
    assert zim_fh.get_text_metadata("Language") == "eng"
    assert zim_fh.get_text_metadata("Publisher") == "openZIM"
    assert zim_fh.get_text_metadata("Creator") == "Kolibri"


def test_zim_illustration(zim_fh: Archive):
    """Ensure ZIM has the 48x48 illustration, made from the channel thumbnail"""

    assert zim_fh.has_illustration(48)


@pytest.mark.parametrize(
    "item_path,expected_mimetype",
    [
        pytest.param("home", "text/html", id="home"),
        pytest.param("favicon.ico", "image/vnd.microsoft.icon", id="favicon.ico"),
        pytest.param("favicon.png", "image/png", id="favicon.png"),
        pytest.param("files/about", "text/html", id="about"),
        pytest.param(
            "assets/bootstrap/bootstrap.min.css", "text/css", id="bootstrap.css"
        ),
        pytest.param("assets/videojs/video.js", JS_MIMETYPES, id="video.js"),
        pytest.param("assets/pdfjs/web/viewer.html", "text/html", id="pdf.js"),
        pytest.param("assets/epub.min.js", JS_MIMETYPES, id="epub.js"),
        pytest.param(
            "assets/perseus/build/frame-perseus.js", JS_MIMETYPES, id="perseus"
        ),
    ],
)
def test_zim_content_expected_files(
    zim_fh: Archive, item_path: str, expected_mimetype: str | set[str]
):
    """Ensure zimui, static assets and JS dependencies are present"""

    expected_file = zim_fh.get_item(item_path)
    assert expected_file
    if isinstance(expected_mimetype, set):
        assert expected_file.mimetype in expected_mimetype
    else:
        assert expected_file.mimetype == expected_mimetype
    assert len(expected_file.content) > 0


def test_zim_content_home_loads_zimui_assets(zim_fh: Archive):
    """Ensure zimui home page only references assets present in the ZIM"""

    home = bytes(zim_fh.get_item("home").content).decode()
    assets = [
        part.split('"', 1)[0]
        for part in home.split('"./assets/')[1:]  # e.g. "./assets/index-xxx.js"
    ]
    assert assets
    for asset in assets:
        assert zim_fh.get_item(f"assets/{asset}")


def test_zim_content_root_topic(root_topic: dict[str, Any]):
    """Ensure channel root topic lists one node of each kind in test channel"""

    assert root_topic["title"] == "Minimal test"
    assert root_topic["parents"] == []
    assert {section["kind"] for section in root_topic["sections"]} == {
        "video",
        "exercise",
        "document",
        "html5",
    }


def test_zim_content_leaf_pages(zim_fh: Archive, root_topic: dict[str, Any]):
    """Ensure every node of root topic has its page and thumbnail in the ZIM"""

    for section in root_topic["sections"]:
        page = zim_fh.get_item(f"files/{section['slug']}/")
        assert page.mimetype == "text/html"
        assert section["title"] in bytes(page.content).decode()

        if section["thumbnail"]:
            thumbnail = zim_fh.get_item(f"thumbnails/{section['thumbnail']}")
            assert thumbnail.mimetype.startswith("image/")
            assert len(thumbnail.content) > 0


def test_zim_content_video(zim_fh: Archive, root_topic: dict[str, Any]):
    """Ensure video page points to a video present in the ZIM"""

    (video,) = (s for s in root_topic["sections"] if s["kind"] == "video")
    page = bytes(zim_fh.get_item(f"files/{video['slug']}/").content).decode()
    video_filename = page.split('<source src="../', 1)[1].split('"', 1)[0]
    video_file = zim_fh.get_item(video_filename)
    assert video_file.mimetype == "video/mp4"
    assert len(video_file.content) > 0
