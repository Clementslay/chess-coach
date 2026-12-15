import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

SAMPLE_PGN = """[Event "Sample Game"]
[Site "Chess.com"]
[Date "2026.01.01"]
[White "Player1"]
[Black "Player2"]
[Result "1-0"]

1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0"""

def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["stockfish_available"] is True

def test_analyze_position():
    res = client.post("/api/game/analyze-position", json={
        "fen": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
    })
    assert res.status_code == 200
    data = res.json()
    assert "best_move_san" in data
    assert data["best_move_san"] is not None

def test_analyze_game():
    res = client.post("/api/game/analyze", json={
        "url_or_pgn": SAMPLE_PGN
    })
    assert res.status_code == 200
    data = res.json()
    assert "header" in data
    assert data["header"]["white"] == "Player1"
    assert data["header"]["black"] == "Player2"
    assert len(data["moves"]) == 7  # 1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7#
    # Check move evaluation properties
    move1 = data["moves"][0]
    assert move1["san"] == "e4"
    assert move1["player"] == "white"
    assert "classification" in move1
    assert "commentary" in move1
    assert len(data["eval_curve"]) > 0
    assert 0 <= data["white_accuracy"] <= 100
    assert 0 <= data["black_accuracy"] <= 100

def test_chesscom_profile():
    # Test public player profile
    res = client.get("/api/player/hikaru/profile")
    assert res.status_code == 200
    data = res.json()
    assert data["username"].lower() == "hikaru"

def test_chesscom_recent_games():
    res = client.get("/api/player/hikaru/games?limit=5")
    assert res.status_code == 200
    games = res.json()
    assert isinstance(games, list)
    assert len(games) > 0
    assert "white_username" in games[0]
    assert "black_username" in games[0]
    assert "url" in games[0]

def test_chesscom_url_regex_extraction():
    from app.services.chesscom_service import ChessComService

    # Test URL and relative path extraction without network request
    share_text = "Check out this #chess game: edong1824 vs clementslay - https://www.chess.com/game/live/187042582808"
    analysis_text = "Check out https://www.chess.com/analysis/game/live/187042582808?ref=share"
    daily_text = "Daily match https://www.chess.com/game/daily/12345"

    assert ChessComService._extract_game_id_and_type(share_text) == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type(analysis_text) == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type(daily_text) == ("12345", "daily")
    assert ChessComService._extract_game_id_and_type("game/live/187042582808") == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type("/game/live/187042582808") == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type("https://www.chess.com/game/187042582808") == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type("game/187042582808") == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type("/game/187042582808") == ("187042582808", "live")
    assert ChessComService._extract_game_id_and_type("game/daily/12345") == ("12345", "daily")
    assert ChessComService._extract_game_id_and_type("https://example.com/game/live/12345") == (None, "live")
    assert ChessComService._extract_game_id_and_type("https://example.com/game/12345") == (None, "live")

