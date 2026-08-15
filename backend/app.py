import os
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

import asyncio
from .database.db_builder import seed_database
from .api.routes_scanner import router as scanner_router, camera_manager, set_main_event_loop
from .api.routes_cards import router as cards_router
from .api.routes_inventory import router as inventory_router
from .api.routes_deck import router as deck_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Register main asyncio event loop for thread-safe websocket broadcasts
    set_main_event_loop(asyncio.get_running_loop())
    # Startup: Ensure database is initialized & seeded
    seed_database()
    # Start native camera capture thread
    camera_manager.start()
    yield
    # Shutdown: Stop camera thread
    camera_manager.stop()

app = FastAPI(
    title="OCG EZ Manager API",
    description="遊戲王 OCG 實體卡片智能掃描與卡冊管理系統後端服務",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(scanner_router)
app.include_router(cards_router)
app.include_router(inventory_router)
app.include_router(deck_router)

# Mount frontend static directory if build exists
# Mount frontend directory for direct access
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@app.get("/")
def serve_index():
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "name": "OCG EZ Manager Backend API",
        "status": "Online",
        "docs_url": "/docs"
    }

@app.get("/style.css")
def serve_css():
    return FileResponse(str(FRONTEND_DIR / "style.css"))

@app.get("/app.js")
def serve_js():
    return FileResponse(str(FRONTEND_DIR / "app.js"))

