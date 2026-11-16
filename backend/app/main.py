import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.services.stockfish_service import stockfish_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("chess-coach")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Chess Coach Backend with Stockfish Engine...")
    logger.info(f"Stockfish Available: {stockfish_service.is_available()} at {stockfish_service.engine_path}")
    yield
    logger.info("Shutting down Stockfish Engine...")
    stockfish_service.close()

app = FastAPI(
    title="Chess Coach & Evaluator API",
    description="Stockfish-powered game review and evaluator for Chess.com matches",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

@app.get("/")
def root():
    return {
        "name": "Chess Coach & Evaluator API",
        "docs_url": "/docs",
        "health": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
