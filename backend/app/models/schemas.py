from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class PlayerProfile(BaseModel):
    username: str
    player_id: Optional[int] = None
    title: Optional[str] = None
    avatar: Optional[str] = None
    country: Optional[str] = None
    status: Optional[str] = None
    rapid_rating: Optional[int] = None
    blitz_rating: Optional[int] = None
    bullet_rating: Optional[int] = None

class GameListItem(BaseModel):
    id: str
    url: str
    white_username: str
    white_rating: Optional[int] = None
    white_result: Optional[str] = None
    black_username: str
    black_rating: Optional[int] = None
    black_result: Optional[str] = None
    time_control: Optional[str] = None
    time_class: Optional[str] = None
    eco: Optional[str] = None
    eco_url: Optional[str] = None
    date: Optional[str] = None
    winner: Optional[str] = None  # "white", "black", "draw"

class FetchGameRequest(BaseModel):
    url_or_pgn: str

class MoveEvaluation(BaseModel):
    ply: int  # 1-based ply (half-move)
    move_number: int  # Full move number (e.g. 1, 2, 3...)
    san: str  # e.g. "e4", "Nf3", "Bxf7+"
    uci: str  # e.g. "e2e4", "g1f3"
    fen_before: str
    fen_after: str
    player: str  # "white" or "black"
    score_cp: Optional[int] = None  # Normalized to side to move or white (+ = White advantage)
    score_mate: Optional[int] = None
    score_display: str  # e.g. "+1.4", "-0.8", "M3", "-M2"
    win_probability: float  # 0.0 to 100.0 (for current player)
    win_prob_drop: float  # Drop in win percentage from best move
    centipawn_loss: int  # CPL >= 0
    classification: str  # BRILLIANT, GREAT, BEST, EXCELLENT, GOOD, BOOK, INACCURACY, MISTAKE, BLUNDER, MISS
    suggested_move_san: Optional[str] = None
    suggested_move_uci: Optional[str] = None
    suggested_score_display: Optional[str] = None
    pv: List[str] = Field(default_factory=list)  # Principal variation SANs
    commentary: str  # Stockfish coach explanation
    tactical_tags: List[str] = Field(default_factory=list)

class GameHeader(BaseModel):
    event: Optional[str] = "Live Chess"
    site: Optional[str] = "Chess.com"
    date: Optional[str] = None
    white: str
    black: str
    result: str
    white_elo: Optional[str] = None
    black_elo: Optional[str] = None
    time_control: Optional[str] = None
    eco: Optional[str] = None
    eco_name: Optional[str] = None
    url: Optional[str] = None

class AccuracySummary(BaseModel):
    white: float  # 0.0 to 100.0%
    black: float  # 0.0 to 100.0%

class ClassificationBreakdown(BaseModel):
    white: Dict[str, int]
    black: Dict[str, int]

class GameAnalysisResponse(BaseModel):
    header: GameHeader
    white_accuracy: float
    black_accuracy: float
    classifications_summary: ClassificationBreakdown
    moves: List[MoveEvaluation]
    eval_curve: List[Dict[str, Any]]
