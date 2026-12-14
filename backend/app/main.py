from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.chores import router as chores_router

app = FastAPI(title="Dormitory Shared Chores API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(chores_router, prefix="/api")

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
