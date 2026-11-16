import io
import math
import logging
import chess
import chess.pgn
from typing import List, Dict, Any, Tuple, Optional
from app.models.schemas import (
    GameHeader,
    MoveEvaluation,
    GameAnalysisResponse,
    ClassificationBreakdown
)
from app.services.stockfish_service import stockfish_service

logger = logging.getLogger(__name__)

# Standard opening book ply dictionary for common ECO lines
BOOK_MOVES = {
    "": ["e4", "d4", "Nf3", "c4"],
    "e4": ["e5", "c5", "e6", "c6", "d6", "Nf6"],
    "e4 e5": ["Nf3", "Nc3", "Bc4", "f4", "d4"],
    "e4 e5 Nf3": ["Nc6", "Nf6", "d6"],
    "e4 e5 Nf3 Nc6": ["Bb5", "Bc4", "d4", "Nc3"],
    "e4 c5": ["Nf3", "Nc3", "c3", "d4"],
    "d4": ["d5", "Nf6", "e6", "f5", "g6"],
    "d4 d5": ["c4", "Nf3", "Bf4", "Nc3", "e3"],
    "d4 Nf6": ["c4", "Nf3", "Bg5", "g3"],
    "d4 Nf6 c4": ["e6", "g6", "c5", "e5"],
}

class EvaluatorService:
    @staticmethod
    def win_probability(score_cp: int) -> float:
        """
        Calculates win percentage (0 to 100) using the standard Lichess/Chess.com logistic curve.
        """
        # Clamp centipawns to reasonable range [-1500, 1500]
        clamped_cp = max(-1500, min(1500, score_cp))
        return 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * clamped_cp)) - 1.0)

    @staticmethod
    def calculate_move_accuracy(win_prob_drop: float) -> float:
        """
        Calculates move accuracy (0-100) from win percentage drop.
        """
        if win_prob_drop <= 0:
            return 100.0
        acc = 103.1668 * math.exp(-0.04354 * win_prob_drop) - 3.1669
        return max(0.0, min(100.0, acc))

    @staticmethod
    def detect_tactical_tags(board_before: chess.Board, move: chess.Move, board_after: chess.Board) -> List[str]:
        tags = []
        piece_moved = board_before.piece_at(move.from_square)
        is_capture = board_before.is_capture(move)

        if board_after.is_check():
            tags.append("#Check")

        if board_before.is_castling(move):
            tags.append("#Castling")
        elif is_capture:
            tags.append("#Capture")

        # Fork detection (moved piece attacks >= 2 higher/equal value opponent pieces)
        if piece_moved:
            to_sq = move.to_square
            opponent_color = not board_before.turn
            attacked_squares = board_after.attacks(to_sq)
            valuable_targets = 0
            for sq in attacked_squares:
                target_piece = board_after.piece_at(sq)
                if target_piece and target_piece.color == opponent_color:
                    if target_piece.piece_type in [chess.QUEEN, chess.ROOK, chess.KING] or target_piece.piece_type > piece_moved.piece_type:
                        valuable_targets += 1
            if valuable_targets >= 2:
                tags.append("#Fork")

        # Hanging piece check
        if piece_moved and not board_before.is_castling(move):
            to_sq = move.to_square
            opponent_color = not board_before.turn
            attackers = board_after.attackers(opponent_color, to_sq)
            defenders = board_after.attackers(board_before.turn, to_sq)
            if attackers and not defenders:
                tags.append("#HangingPiece")

        # Development tag
        if piece_moved and piece_moved.piece_type in [chess.KNIGHT, chess.BISHOP]:
            rank = chess.square_rank(move.from_square)
            if (board_before.turn == chess.WHITE and rank == 0) or (board_before.turn == chess.BLACK and rank == 7):
                tags.append("#Development")

        return tags

    @staticmethod
    def generate_stockfish_commentary(
        classification: str,
        san: str,
        suggested_san: Optional[str],
        score_display: str,
        suggested_score_display: Optional[str],
        win_prob_drop: float,
        tactical_tags: List[str],
        board_before: chess.Board,
        move: chess.Move
    ) -> str:
        piece = board_before.piece_at(move.from_square)
        piece_name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"

        if classification == "BOOK":
            return f"{san} is standard opening theory, establishing board control according to well-known master practice."

        if classification == "BRILLIANT":
            return f"Brilliant move! You sacrificed material to force a decisive positional or tactical advantage. The engine fully confirms this calculation ({score_display})."

        if classification == "BEST":
            desc = "controls key squares and maintains pressure"
            if "#Check" in tactical_tags:
                desc = "delivers a crisp check restricting the enemy king"
            elif "#Capture" in tactical_tags:
                desc = "executes the most accurate capture on the board"
            elif "#Castling" in tactical_tags:
                desc = "tucks the king to safety and activates the rook"
            return f"Best move! {piece_name} to {san} {desc}. Stockfish evaluates this as the optimal continuation ({score_display})."

        if classification == "EXCELLENT":
            return f"An excellent move. {san} preserves nearly all your advantage ({score_display}) and keeps strong active coordination."

        if classification == "GOOD":
            return f"A solid, sensible move. While playable ({score_display}), Stockfish slightly preferred {suggested_san} ({suggested_score_display})."

        if classification == "INACCURACY":
            diff = f"Stockfish recommends {suggested_san} ({suggested_score_display}), which is cleaner than {san} ({score_display})."
            if "#HangingPiece" in tactical_tags:
                return f"An inaccuracy. {san} leaves a piece loosely defended. {diff}"
            return f"An inaccuracy. {san} releases some pressure. {diff}"

        if classification == "MISTAKE":
            diff = f"The best response was {suggested_san} ({suggested_score_display}), whereas {san} leaves your position at {score_display}."
            if "#HangingPiece" in tactical_tags:
                return f"Mistake! {san} neglects defense and creates a tactical target. {diff}"
            return f"Mistake! Playing {san} allows the opponent to seize initiative. {diff}"

        if classification == "BLUNDER":
            diff = f"Stockfish strongly recommended {suggested_san} ({suggested_score_display}) instead of {san} ({score_display})."
            if "#HangingPiece" in tactical_tags:
                return f"Blunder (??): {san} hangs material without sufficient compensation. {diff}"
            return f"Blunder (??): This significantly damages your position and swings the evaluation. {diff}"

        if classification == "MISS":
            return f"Missed opportunity! You had a sharp tactical advantage with {suggested_san} ({suggested_score_display}), but played {san} ({score_display})."

        return f"{san} played. Stockfish eval: {score_display}."

    @classmethod
    def evaluate_game(cls, pgn_text: str, max_plies: int = 200) -> GameAnalysisResponse:
        pgn_io = io.StringIO(pgn_text)
        game = chess.pgn.read_game(pgn_io)
        if not game:
            raise ValueError("Could not parse chess game from PGN.")

        # Headers
        h = game.headers
        header = GameHeader(
            event=h.get("Event", "Live Chess"),
            site=h.get("Site", "Chess.com"),
            date=h.get("Date", ""),
            white=h.get("White", "White"),
            black=h.get("Black", "Black"),
            result=h.get("Result", "*"),
            white_elo=h.get("WhiteElo"),
            black_elo=h.get("BlackElo"),
            time_control=h.get("TimeControl"),
            eco=h.get("ECO"),
            eco_name=h.get("ECOUrl", "").split("/")[-1] if h.get("ECOUrl") else None,
            url=h.get("Link")
        )

        board = game.board()
        all_moves = list(game.mainline_moves())[:max_plies]

        moves_evaluations: List[MoveEvaluation] = []
        eval_curve: List[Dict[str, Any]] = []

        white_accuracies: List[float] = []
        black_accuracies: List[float] = []

        classification_counts: Dict[str, Dict[str, int]] = {
            "white": {"BRILLIANT": 0, "GREAT": 0, "BEST": 0, "EXCELLENT": 0, "GOOD": 0, "BOOK": 0, "INACCURACY": 0, "MISTAKE": 0, "BLUNDER": 0, "MISS": 0},
            "black": {"BRILLIANT": 0, "GREAT": 0, "BEST": 0, "EXCELLENT": 0, "GOOD": 0, "BOOK": 0, "INACCURACY": 0, "MISTAKE": 0, "BLUNDER": 0, "MISS": 0}
        }

        # Track move history string for book detection
        san_history: List[str] = []

        # Initial position curve point
        eval_curve.append({
            "ply": 0,
            "move_number": 0,
            "san": "Start",
            "score": 0.2,
            "win_prob": 50.0
        })

        for i, move in enumerate(all_moves):
            ply = i + 1
            move_number = (i // 2) + 1
            is_white = board.turn == chess.WHITE
            player_str = "white" if is_white else "black"
            fen_before = board.fen()

            # 1. Stockfish evaluation BEFORE the move
            pre_eval = stockfish_service.evaluate_board(board)
            best_move = pre_eval["best_move"]
            score_white_cp_before = pre_eval["score_white_cp"]

            # Current player's score before move
            score_player_before = score_white_cp_before if is_white else -score_white_cp_before
            win_prob_before = cls.win_probability(score_player_before)

            # Suggested move SAN
            suggested_move_san = board.san(best_move) if best_move and best_move in board.legal_moves else None
            suggested_move_uci = best_move.uci() if best_move else None

            # Principal variation SANs
            pv_sans: List[str] = []
            if pre_eval.get("pv"):
                temp_board = board.copy()
                for pv_m in pre_eval["pv"][:5]:
                    if pv_m in temp_board.legal_moves:
                        pv_sans.append(temp_board.san(pv_m))
                        temp_board.push(pv_m)

            # Move SAN played
            san = board.san(move)
            uci = move.uci()
            san_history.append(san)

            # Make the move
            board.push(move)
            fen_after = board.fen()

            # 2. Stockfish evaluation AFTER the move
            post_eval = stockfish_service.evaluate_board(board)
            score_white_cp_after = post_eval["score_white_cp"]
            score_display = post_eval["score_display"]

            # Current player's score after move
            score_player_after = score_white_cp_after if is_white else -score_white_cp_after
            win_prob_after = cls.win_probability(score_player_after)

            # Tactical tags
            board_before = chess.Board(fen_before)
            tactical_tags = cls.detect_tactical_tags(board_before, move, board)

            # Centipawn loss and Win% drop
            centipawn_loss = max(0, score_player_before - score_player_after)
            win_prob_drop = max(0.0, win_prob_before - win_prob_after)

            # Check if this is a known opening book move
            history_key = " ".join(san_history[:-1])
            is_book = False
            if ply <= 12 and history_key in BOOK_MOVES and san in BOOK_MOVES[history_key]:
                is_book = True

            # Classification logic
            classification = "GOOD"
            if is_book and win_prob_drop < 1.5:
                classification = "BOOK"
            elif move == best_move or (win_prob_drop < 0.8 and centipawn_loss < 8):
                # Check for brilliant sacrifice:
                # sacrificed piece value, resulting position winning (>= +150), and was best move
                is_sacrifice = False
                captured = board_before.piece_at(move.to_square)
                moved_piece = board_before.piece_at(move.from_square)
                if moved_piece and moved_piece.piece_type in [chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN]:
                    if "#HangingPiece" in tactical_tags and (not captured or captured.piece_type < moved_piece.piece_type):
                        if score_player_after >= 150:
                            is_sacrifice = True

                if is_sacrifice:
                    classification = "BRILLIANT"
                else:
                    classification = "BEST"
            elif win_prob_drop < 2.0 and centipawn_loss < 25:
                classification = "EXCELLENT"
            elif win_prob_drop < 5.0:
                classification = "GOOD"
            elif win_prob_drop < 12.0:
                classification = "INACCURACY"
            elif win_prob_drop < 22.0:
                classification = "MISTAKE"
            else:
                # Check if it was a missed tactic (position was winning before)
                if win_prob_before >= 75.0 and win_prob_drop >= 20.0:
                    classification = "MISS"
                else:
                    classification = "BLUNDER"

            classification_counts[player_str][classification] = classification_counts[player_str].get(classification, 0) + 1

            # Move accuracy for CAPS
            move_acc = cls.calculate_move_accuracy(win_prob_drop)
            if is_white:
                white_accuracies.append(move_acc)
            else:
                black_accuracies.append(move_acc)

            # Commentary
            suggested_score_disp = pre_eval["score_display"]
            commentary = cls.generate_stockfish_commentary(
                classification=classification,
                san=san,
                suggested_san=suggested_move_san,
                score_display=score_display,
                suggested_score_display=suggested_score_disp,
                win_prob_drop=win_prob_drop,
                tactical_tags=tactical_tags,
                board_before=board_before,
                move=move
            )

            # Score for eval curve (from White perspective)
            eval_float = round(score_white_cp_after / 100.0, 2)
            eval_curve.append({
                "ply": ply,
                "move_number": move_number,
                "san": san,
                "player": player_str,
                "score": eval_float,
                "win_prob": round(cls.win_probability(score_white_cp_after), 1)
            })

            moves_evaluations.append(MoveEvaluation(
                ply=ply,
                move_number=move_number,
                san=san,
                uci=uci,
                fen_before=fen_before,
                fen_after=fen_after,
                player=player_str,
                score_cp=score_white_cp_after,
                score_mate=post_eval["score_white_mate"],
                score_display=score_display,
                win_probability=round(win_prob_after, 1),
                win_prob_drop=round(win_prob_drop, 1),
                centipawn_loss=int(centipawn_loss),
                classification=classification,
                suggested_move_san=suggested_move_san,
                suggested_move_uci=suggested_move_uci,
                suggested_score_display=suggested_score_disp,
                pv=pv_sans,
                commentary=commentary,
                tactical_tags=tactical_tags
            ))

        # Overall Game Accuracies
        white_avg = round(sum(white_accuracies) / len(white_accuracies), 1) if white_accuracies else 80.0
        black_avg = round(sum(black_accuracies) / len(black_accuracies), 1) if black_accuracies else 80.0

        return GameAnalysisResponse(
            header=header,
            white_accuracy=white_avg,
            black_accuracy=black_avg,
            classifications_summary=ClassificationBreakdown(
                white=classification_counts["white"],
                black=classification_counts["black"]
            ),
            moves=moves_evaluations,
            eval_curve=eval_curve
        )
