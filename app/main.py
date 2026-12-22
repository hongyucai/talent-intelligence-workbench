"""Standalone FastAPI entrypoint for the Talent Intelligence Workbench.

Run locally:
    uvicorn app.main:app --port 8000 --reload

The app serves the vanilla JS frontend from /talent and the read-only API under
/talent/api. It never accepts or stores candidate PII.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from jobintel.talent_api import API_VERSION, router as talent_api_router

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web" / "talent"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Talent Intelligence Workbench",
        version=API_VERSION,
        description=(
            "Consent-first 招聘寻源工作台 · 大疆 2027 校招公开案例。"
            " Official public-page snapshot; case simulation, not a DJI report; no PII."
        ),
    )

    app.include_router(talent_api_router)

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse(url="/talent", status_code=307)

    @app.get("/health", include_in_schema=False)
    def health() -> dict:
        return {"ok": True, "app": "talent-intelligence-workbench", "api_version": API_VERSION,
                "frontend": "/talent", "api": "/talent/api/health"}

    @app.get("/talent", include_in_schema=False)
    def talent_page() -> FileResponse:
        response = FileResponse(WEB / "index.html", media_type="text/html")
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return response

    # Mounted after the /talent page route; /talent/api/* was registered before
    # this mount so the JSON API keeps priority.
    app.mount("/talent", StaticFiles(directory=WEB, html=True), name="talent")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
