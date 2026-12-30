import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.core import health
from backend.modules.ae.router import router as ae_router
from backend.modules.rma.router import router as rma_router

app = FastAPI(title="case-desk")
app.include_router(health.router)
app.include_router(ae_router)
app.include_router(rma_router)

DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")
if os.path.isdir(DIST):
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
