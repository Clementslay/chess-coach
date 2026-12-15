import re
import httpx
from typing import Dict, Any, List, Optional
from app.models.schemas import PlayerProfile, GameListItem

HEADERS = {
    "User-Agent": "chess-coach-evaluator (contact: clementfranklin@example.com)"
}

class ChessComService:
    @staticmethod
    async def get_player_profile(username: str) -> PlayerProfile:
        clean_user = username.strip().lower()
        async with httpx.AsyncClient(timeout=10.0, headers=HEADERS) as client:
            res = await client.get(f"https://api.chess.com/pub/player/{clean_user}")
            if res.status_code == 404:
                raise ValueError(f"Chess.com user '{username}' not found.")
            res.raise_for_status()
            data = res.json()

            # Stats (ratings)
            stats_res = await client.get(f"https://api.chess.com/pub/player/{clean_user}/stats")
            stats_data = stats_res.json() if stats_res.status_code == 200 else {}

            rapid = stats_data.get("chess_rapid", {}).get("last", {}).get("rating")
            blitz = stats_data.get("chess_blitz", {}).get("last", {}).get("rating")
            bullet = stats_data.get("chess_bullet", {}).get("last", {}).get("rating")

            return PlayerProfile(
                username=data.get("username", username),
                player_id=data.get("player_id"),
                title=data.get("title"),
                avatar=data.get("avatar"),
                country=data.get("country"),
                status=data.get("status"),
                rapid_rating=rapid,
                blitz_rating=blitz,
                bullet_rating=bullet
            )

    @staticmethod
    async def get_player_recent_games(username: str, limit: int = 20) -> List[GameListItem]:
        clean_user = username.strip().lower()
        async with httpx.AsyncClient(timeout=12.0, headers=HEADERS) as client:
            archives_res = await client.get(f"https://api.chess.com/pub/player/{clean_user}/games/archives")
            if archives_res.status_code == 404:
                raise ValueError(f"Player '{username}' not found.")
            archives_res.raise_for_status()
            archives = archives_res.json().get("archives", [])

            if not archives:
                return []

            # Check up to 2 latest archives
            selected_archives = archives[-2:]
            selected_archives.reverse()

            collected_games: List[GameListItem] = []
            for archive_url in selected_archives:
                res = await client.get(archive_url)
                if res.status_code != 200:
                    continue
                games_data = res.json().get("games", [])
                games_data.reverse()  # Latest first

                for g in games_data:
                    url = g.get("url", "")
                    game_id = url.split("/")[-1] if url else ""
                    white = g.get("white", {})
                    black = g.get("black", {})

                    w_user = white.get("username", "White")
                    b_user = black.get("username", "Black")
                    w_res = white.get("result", "")
                    b_res = black.get("result", "")

                    winner = "draw"
                    if w_res == "win":
                        winner = "white"
                    elif b_res == "win":
                        winner = "black"

                    # Format date from end_time timestamp or pgn
                    end_time = g.get("end_time")
                    date_str = ""
                    if end_time:
                        import datetime
                        date_str = datetime.datetime.fromtimestamp(end_time, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")

                    eco_url = g.get("eco", "")
                    eco_code = eco_url.split("/")[-1] if eco_url else ""

                    collected_games.append(GameListItem(
                        id=game_id,
                        url=url,
                        white_username=w_user,
                        white_rating=white.get("rating"),
                        white_result=w_res,
                        black_username=b_user,
                        black_rating=black.get("rating"),
                        black_result=b_res,
                        time_control=g.get("time_control"),
                        time_class=g.get("time_class"),
                        eco=eco_code,
                        eco_url=eco_url,
                        date=date_str,
                        winner=winner
                    ))

                    if len(collected_games) >= limit:
                        break
                if len(collected_games) >= limit:
                    break

            return collected_games

    @staticmethod
    def _extract_game_id_and_type(text: str) -> tuple[Optional[str], str]:
        """Extract Chess.com game ID and type ('live' or 'daily') from a URL, path, or ID."""
        live_match = (
            re.search(r"chess\.com/(?:game/|analysis/game/)?live/(\d+)", text, re.IGNORECASE)
            or re.search(r"chess\.com/live/game/(\d+)", text, re.IGNORECASE)
            or re.search(r"chess\.com/(?:analysis/)?game/(\d+)", text, re.IGNORECASE)
            or re.search(r"(?:^|\s)/?(?:analysis/)?game/live/(\d+)", text, re.IGNORECASE)
            or re.search(r"(?:^|\s)/?live/game/(\d+)", text, re.IGNORECASE)
            or re.search(r"(?:^|\s)/?(?:analysis/)?game/(\d+)", text, re.IGNORECASE)
        )
        daily_match = (
            re.search(r"chess\.com/(?:game/|analysis/game/)?daily/(\d+)", text, re.IGNORECASE)
            or re.search(r"(?:^|\s)/?(?:analysis/)?game/daily/(\d+)", text, re.IGNORECASE)
        )

        if live_match:
            return live_match.group(1), "live"
        if daily_match:
            return daily_match.group(1), "daily"
        if text.isdigit():
            return text, "live"
        return None, "live"

    @staticmethod
    async def get_game_pgn(url_or_pgn: str) -> Dict[str, Any]:
        text = url_or_pgn.strip()
        # If input is already raw PGN
        if "[Event " in text or ("1." in text and ("e4" in text or "d4" in text or "Nf3" in text or "c4" in text)):
            return {"pgn": text, "source": "raw_pgn"}

        game_id, game_type = ChessComService._extract_game_id_and_type(text)

        if not game_id:
            raise ValueError("Invalid Chess.com match URL or PGN. Please provide a link like 'https://www.chess.com/game/live/184727190848' or paste a PGN.")

        async with httpx.AsyncClient(timeout=15.0, headers=HEADERS) as client:
            # First fetch callback data
            callback_url = f"https://www.chess.com/callback/{game_type}/game/{game_id}"
            cb_res = await client.get(callback_url)
            if cb_res.status_code != 200:
                raise ValueError(f"Could not load Chess.com match {game_id} (Status {cb_res.status_code}).")

            cb_data = cb_res.json()
            game_obj = cb_data.get("game", {})
            pgn_headers = game_obj.get("pgnHeaders", {})

            # If callback already includes full pgn
            if "pgn" in game_obj and game_obj["pgn"]:
                return {
                    "pgn": game_obj["pgn"],
                    "headers": pgn_headers,
                    "url": f"https://www.chess.com/game/{game_type}/{game_id}",
                    "source": "chesscom_callback"
                }

            white_name = pgn_headers.get("White")
            date_str = pgn_headers.get("Date", "")  # e.g. "2026.10.02"

            if white_name and date_str:
                parts = date_str.split(".")
                if len(parts) >= 2:
                    year, month = parts[0], parts[1].zfill(2)
                    archive_url = f"https://api.chess.com/pub/player/{white_name.lower()}/games/{year}/{month}"
                    arc_res = await client.get(archive_url)
                    if arc_res.status_code == 200:
                        games = arc_res.json().get("games", [])
                        for g in games:
                            if str(game_id) in g.get("url", ""):
                                return {
                                    "pgn": g.get("pgn"),
                                    "headers": pgn_headers,
                                    "url": g.get("url"),
                                    "source": "chesscom_archive"
                                }

            # If archive didn't return or game was very recent, reconstruct PGN from pgnHeaders and moveList/FEN
            reconstructed_pgn = ChessComService._reconstruct_pgn(game_obj)
            return {
                "pgn": reconstructed_pgn,
                "headers": pgn_headers,
                "url": f"https://www.chess.com/game/{game_type}/{game_id}",
                "source": "reconstructed"
            }

    @staticmethod
    def _reconstruct_pgn(game_obj: Dict[str, Any]) -> str:
        headers = game_obj.get("pgnHeaders", {})
        lines = []
        for k, v in headers.items():
            lines.append(f'[{k} "{v}"]')
        lines.append("")
        # If there's a moveList or pgn text
        if "pgn" in game_obj and game_obj["pgn"]:
            return game_obj["pgn"]
        return "\n".join(lines)
