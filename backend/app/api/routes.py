import logging
import chess
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.models.schemas import (
    PlayerProfile,
    GameListItem,
    FetchGameRequest,
    GameAnalysisResponse
)
from app.services.chesscom_service import ChessComService
from app.services.stockfish_service import stockfish_service
from app.services.evaluator_service import EvaluatorService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chess"])

class PositionAnalysisRequest(BaseModel):
    fen: str
    depth: Optional[int] = 14

@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "stockfish_available": stockfish_service.is_available(),
        "stockfish_path": stockfish_service.engine_path,
        "engine_depth": stockfish_service.depth
    }

@router.get("/player/{username}/profile", response_model=PlayerProfile)
async def get_player_profile(username: str):
    try:
        return await ChessComService.get_player_profile(username)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error fetching player profile: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch profile: {str(e)}")

@router.get("/player/{username}/games", response_model=List[GameListItem])
async def get_player_games(username: str, limit: int = Query(20, ge=1, le=50)):
    try:
        return await ChessComService.get_player_recent_games(username, limit=limit)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error fetching player games: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch games: {str(e)}")

@router.post("/game/fetch-by-url")
async def fetch_game_by_url(req: FetchGameRequest):
    try:
        return await ChessComService.get_game_pgn(req.url_or_pgn)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error fetching game: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch game: {str(e)}")

@router.post("/game/analyze", response_model=GameAnalysisResponse)
async def analyze_game(req: FetchGameRequest):
    try:
        # First resolve PGN if a URL is provided
        res = await ChessComService.get_game_pgn(req.url_or_pgn)
        pgn = res.get("pgn", "")
        if not pgn:
            raise ValueError("Empty PGN received.")

        # Run Stockfish evaluator
        analysis = EvaluatorService.evaluate_game(pgn)
        return analysis
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error analyzing game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.post("/game/analyze-position")
def analyze_position(req: PositionAnalysisRequest):
    try:
        board = chess.Board(req.fen)
        eval_data = stockfish_service.evaluate_board(board, depth=req.depth)
        best_move = eval_data["best_move"]

        return {
            "fen": req.fen,
            "best_move_uci": best_move.uci() if best_move else None,
            "best_move_san": board.san(best_move) if best_move and best_move in board.legal_moves else None,
            "score_display": eval_data["score_display"],
            "score_cp": eval_data["score_white_cp"],
            "score_mate": eval_data["score_white_mate"],
            "pv": [m.uci() for m in eval_data.get("pv", [])[:5]]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Position evaluation error: {str(e)}")
