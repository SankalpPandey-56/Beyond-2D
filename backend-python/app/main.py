import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import HOST, PORT, CORS_ORIGINS
from .api.routes import router

app = FastAPI(
    title="Beyond-2D Python Backend (Version B)",
    description="Deterministic Architectural Floor-Plan to 3D Generation Engine using FastAPI, OpenCV, Shapely & Trimesh.",
    version="2.0.0",
)

# Enable CORS using configured origins (avoid wildcard + credentials spec violation)
allow_wildcard = "*" in CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_wildcard else CORS_ORIGINS,
    allow_credentials=not allow_wildcard,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
async def root():
    return {
        "message": "Beyond-2D Version B Python Engine Active",
        "documentation": "/docs",
        "health": "/health",
        "analyzeEndpoint": "/api/analyze-floorplan"
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
