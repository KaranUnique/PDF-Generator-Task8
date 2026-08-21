"""
PDF report generator API.

Stage 0: just a health check. Later stages add the report pipeline
(query -> render -> store -> serve) directly onto this same app.
"""
from fastapi import FastAPI

app = FastAPI(title="PDF report generator")


@app.get("/health")
def health():
    return {"status": "ok"}
