import os
import shutil
import logging
import chess
import chess.engine
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

POSSIBLE_STOCKFISH_PATHS = [
    "/usr/games/stockfish",
    "/usr/bin/stockfish",
    "/usr/local/bin/stockfish",
    "/opt/homebrew/bin/stockfish",
    shutil.which("stockfish") or ""
]

class StockfishService:
    def __init__(self, depth: int = 14, time_limit: float = 0.15):
        self.depth = depth
        self.time_limit = time_limit
        self.engine_path = self._find_stockfish()
        self._engine: Optional[chess.engine.SimpleEngine] = None

    def _find_stockfish(self) -> Optional[str]:
        for path in POSSIBLE_STOCKFISH_PATHS:
            if path and os.path.isfile(path) and os.access(path, os.X_OK):
                logger.info(f"Found Stockfish at {path}")
                return path
        return None

    def is_available(self) -> bool:
        return self.engine_path is not None

    def get_engine(self) -> chess.engine.SimpleEngine:
        if self._engine is None:
            if not self.engine_path:
                raise RuntimeError("Stockfish binary not found on system. Please run 'brew install stockfish'.")
            self._engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
            # Set thread and hash options for snappy responsive evaluations
            try:
                self._engine.configure({"Threads": 2, "Hash": 32})
            except Exception as e:
                logger.warning(f"Engine configuration warning: {e}")
        return self._engine

    def close(self):
        if self._engine:
            try:
                self._engine.quit()
            except Exception:
                pass
            self._engine = None

    def evaluate_board(self, board: chess.Board, depth: Optional[int] = None) -> Dict[str, Any]:
        """
        Evaluates a chess position using Stockfish.
        Returns:
            - best_move: chess.Move or None
            - score_white_cp: centipawns from White's perspective (+ = White advantage)
            - score_white_mate: mate in N (+ = White mate, - = Black mate)
            - score_display: string (e.g. "+1.4", "-0.8", "M3")
            - pv: list of moves in the principal variation
        """
        engine = self.get_engine()
        limit_depth = depth or self.depth
        limit = chess.engine.Limit(depth=limit_depth, time=self.time_limit)

        try:
            info = engine.analyse(board, limit)
        except Exception as e:
            logger.error(f"Error during engine analysis: {e}")
            # Try restarting engine once
            self.close()
            engine = self.get_engine()
            info = engine.analyse(board, limit)

        best_move = None
        pv_moves = info.get("pv", [])
        if pv_moves:
            best_move = pv_moves[0]

        score = info.get("score")
        score_white_cp = None
        score_white_mate = None
        score_display = "0.0"

        if score:
            white_score = score.white()
            if white_score.is_mate():
                score_white_mate = white_score.mate()
                if score_white_mate is not None:
                    score_display = f"M{abs(score_white_mate)}" if score_white_mate > 0 else f"-M{abs(score_white_mate)}"
                    # High centipawn equivalent for win% math
                    score_white_cp = 10000 if score_white_mate > 0 else -10000
            else:
                score_white_cp = white_score.score()
                if score_white_cp is not None:
                    eval_float = score_white_cp / 100.0
                    sign = "+" if eval_float > 0 else ""
                    score_display = f"{sign}{eval_float:.1f}"

        return {
            "best_move": best_move,
            "score_white_cp": score_white_cp or 0,
            "score_white_mate": score_white_mate,
            "score_display": score_display,
            "pv": pv_moves,
            "depth": info.get("depth", limit_depth)
        }

stockfish_service = StockfishService()
