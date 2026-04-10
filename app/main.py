from fastapi import FastAPI

from app.corpus.router import router as corpus_router

app = FastAPI(title="SoundsRight", version="0.1.0")
app.include_router(corpus_router)


@app.get("/health")
def health():
    return {"status": "ok"}
