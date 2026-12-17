"""CRR Routing web surface - the supplied "Follow a load" frontend.

Serves the supplied experience at the application entry. Assets are served from
a static mount; the document references them by absolute path. The experience is
the supplied one (catalog, district canvas, motion plates, bilingual copy) - not
redesigned here.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()

STATIC_URL = "/routing-static"
_INDEX = Path(__file__).parent / "static" / "routing" / "index.html"
_REFS = ("design.css", "catalog.js", "district.js", "motion.js", "experience.js")


def _index_html() -> str:
    html = _INDEX.read_text(encoding="utf-8")
    for name in _REFS:
        html = html.replace(f'"{name}"', f'"{STATIC_URL}/{name}"')
    return html


def _response() -> HTMLResponse:
    return HTMLResponse(
        _index_html(), headers={"Cache-Control": "no-store, must-revalidate"}
    )


@router.get("/", response_class=HTMLResponse)
def routing_root():
    """Application entry: the supplied routing experience."""
    return _response()


@router.get("/routing", response_class=HTMLResponse)
def routing_page():
    return _response()
