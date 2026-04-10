from fastapi import FastAPI

from app.corpus.router import router as corpus_router
from app.generator.router import router as generator_router
from app.rubric.router import router as rubric_router
from app.scorer.router import router as scorer_router

app = FastAPI(title="SoundsRight", version="0.1.0")
app.include_router(corpus_router)
app.include_router(rubric_router)
app.include_router(generator_router)
app.include_router(scorer_router)


@app.get("/health")
def health():
    return {"status": "ok"}
