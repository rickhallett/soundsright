from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.corpus.router import router as corpus_router
from app.generator.router import router as generator_router
from app.rubric.router import router as rubric_router
from app.scorer.router import router as scorer_router
from app.web.router import router as web_router

app = FastAPI(title="SoundsRight", version="0.1.0")

# Static files — mount before routers to avoid path conflicts
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")

app.include_router(corpus_router)
app.include_router(rubric_router)
app.include_router(generator_router)
app.include_router(scorer_router)
app.include_router(web_router)


@app.get("/health")
def health():
    return {"status": "ok"}
