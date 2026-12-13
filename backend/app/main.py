from fastapi import FastAPI
from app.routers.chores import router as chores_router

app = FastAPI(title="Dormitory Shared Chores API", version="0.1.0")
app.include_router(chores_router, prefix="/api")

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
