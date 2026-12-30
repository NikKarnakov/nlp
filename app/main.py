from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import close_pool, db_conn
from .features import router


@asynccontextmanager
async def lifespan(app):
    yield
    close_pool()


app = FastAPI(title="Рифмы · Poetry API", version="1.0.0", lifespan=lifespan)
app.include_router(router)
web = Path(__file__).parent / "web"
app.mount("/assets", StaticFiles(directory=web), name="assets")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(web / "index.html")


@app.get("/health", summary="Проверка соединения с PostgreSQL")
def health(conn=Depends(db_conn)):
    conn.execute("SELECT 1")
    return {"database": "ok"}
