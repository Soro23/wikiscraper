import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uuid
import threading
from datetime import datetime

import database
import scraper
import translator

app = FastAPI(title="WikiScraper API")

database.init_collections()


class ScrapeRequest(BaseModel):
    url: str
    max_pages: int = 50
    translate: bool = True


def _json_serializable(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


def run_scrape(session_id: str, url: str, max_pages: int, translate: bool):
    try:
        # Phase 1 + 2: discover & scrape (progress updated per page inside scraper)
        pages = scraper.scrape_wiki(url, max_pages, session_id)

        if not pages:
            database.update_progress(session_id, {
                "status": "error",
                "error": "No se encontraron páginas para scrapear."
            })
            return

        # Phase 3: translation (50-100 %)
        if translate:
            database.update_progress(session_id, {
                "status": "translating",
                "current_page": "Iniciando traducción al español…",
                "percentage": 50
            })
            total = len(pages)
            for i, page in enumerate(pages):
                translator.translate_page_content(page["url"])
                done = i + 1
                pct = 50 + (done / total) * 50
                database.update_progress(session_id, {
                    "translated_pages": done,
                    "current_page": page["title"],
                    "current_url": page["url"],
                    "percentage": round(pct, 1),
                    "status": "translating"
                })

        database.update_progress(session_id, {
            "status": "completed",
            "percentage": 100,
            "current_page": "Extracción completada",
            "current_url": ""
        })

    except Exception as e:
        database.update_progress(session_id, {
            "status": "error",
            "error": str(e)
        })


@app.post("/api/scrape")
async def start_scrape(request: ScrapeRequest):
    if not request.url.startswith("http"):
        raise HTTPException(status_code=400, detail="La URL debe empezar por http:// o https://")

    session_id = str(uuid.uuid4())

    database.update_progress(session_id, {
        "session_id": session_id,
        "url": request.url,
        "total_pages": request.max_pages,
        "scraped_pages": 0,
        "translated_pages": 0,
        "current_page": "Iniciando…",
        "current_url": request.url,
        "status": "starting",
        "percentage": 0
    })

    thread = threading.Thread(
        target=run_scrape,
        args=(session_id, request.url, request.max_pages, request.translate),
        daemon=True
    )
    thread.start()

    return {"session_id": session_id, "status": "started"}


@app.get("/api/progress/{session_id}")
async def get_progress(session_id: str):
    progress = database.get_progress(session_id)
    if not progress:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    return progress


@app.get("/api/pages")
async def get_pages():
    return database.get_all_pages()


@app.get("/api/pages/{url:path}")
async def get_page(url: str):
    page = database.get_page_by_url(url)
    if not page:
        raise HTTPException(status_code=404, detail="Página no encontrada")
    return page


@app.get("/api/categories")
async def get_categories():
    db = database.get_database()
    return list(db.categories.find({}, {"_id": 0}))


@app.get("/api/export")
async def export_all():
    """Export all scraped pages as a downloadable JSON file."""
    pages = database.get_all_pages()
    categories = list(database.get_database().categories.find({}, {"_id": 0}))
    payload = {
        "exported_at": datetime.utcnow().isoformat(),
        "total_pages": len(pages),
        "total_categories": len(categories),
        "pages": pages,
        "categories": categories
    }
    content = json.dumps(payload, ensure_ascii=False, indent=2, default=_json_serializable)
    return JSONResponse(
        content=json.loads(content),
        headers={"Content-Disposition": "attachment; filename=wikiscraper_export.json"}
    )


@app.delete("/api/pages")
async def clear_pages():
    """Remove all scraped pages from the database."""
    db = database.get_database()
    db.pages.delete_many({})
    db.categories.delete_many({})
    return {"status": "ok", "message": "Base de datos limpiada"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
