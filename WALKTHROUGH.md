# Walkthrough: Stockfish Chess Evaluator & Coach for Chess.com

We have built and verified a full-stack Chess Evaluator web application powered by **Stockfish 19 UCI** (no AI/LLM models). The application allows users to search Chess.com matches by player username or direct game link, review games move-by-move with Stockfish's suggested move at every turn, read concrete tactical commentary, and view accuracy breakdowns and evaluation graphs.

---

## 🏛️ Architecture & Components Created

```mermaid
flowchart TD
    subgraph Frontend["Frontend (React 19 + Vite + Tailwind + react-chessboard)"]
        UI["Match Search / Username / Link / PGN"] --> Board["Interactive Chessboard + Dual Arrows"]
        Board --> EvalBar["Dynamic Evaluation Bar (+/- cp, M3)"]
        Board --> Coach["Stockfish Coach Panel (Best Move, CPL, Commentary, PV)"]
        Board --> History["Interactive Move List (Classification Badges)"]
        Board --> AccSummary["Game Review Summary (White/Black Accuracy)"]
        Board --> FlowChart["Evaluation Flow Curve"]
    end

    subgraph Backend["Backend (FastAPI + Python-Chess + Stockfish 19)"]
        API["FastAPI Endpoints (/api/...)"]
        API --> ChessCom["Chess.com REST & Live Callback Resolver"]
        API --> SFService["Stockfish UCI Engine Controller"]
        API --> Evaluator["Centipawn Loss, Win% & CAPS Accuracy Engine"]
        API --> Commentary["Engine Tactical Commentary Generator"]
    end

    UI -->|"Fetch Game & Profile"| API
    Board -->|"Full Game Stockfish Analysis"| API
    ChessCom -->|"Public API & Archive"| CC["Chess.com Public Archives"]
    SFService -->|"UCI Protocol"| SFBin["/opt/homebrew/bin/stockfish"]
```

### 1. Backend (`backend/`)
- [backend/app/main.py](file:///Users/clementfranklin/Documents/chess-coach/backend/app/main.py): FastAPI application with CORS middleware, lifespan lifecycle management, and route mounting.
- [backend/app/services/stockfish_service.py](file:///Users/clementfranklin/Documents/chess-coach/backend/app/services/stockfish_service.py): Manages Stockfish 19 UCI engine via `python-chess`, evaluates positions at depth 14–18, and extracts principal variations (PV) and centipawn/mate scores.
- [backend/app/services/chesscom_service.py](file:///Users/clementfranklin/Documents/chess-coach/backend/app/services/chesscom_service.py): Communicates with Chess.com public REST API and callback endpoints. Resolves live games, daily games, player profiles, and monthly archives.
- [backend/app/services/evaluator_service.py](file:///Users/clementfranklin/Documents/chess-coach/backend/app/services/evaluator_service.py):
  - Logistic win probability: $P(\text{win}) = 50 + 50 \times \left(\frac{2}{1 + e^{-0.00368208 \times \text{cp}}} - 1\right)$.
  - Move classifications: **Brilliant (!!)**, **Great (!)</strong>, **Best (★)**, **Excellent**, **Good**, **Book (📖)**, **Inaccuracy (?!)**, **Mistake (?)**, **Blunder (??)**, **Miss (✕)**.
  - Tactical theme detection: `#Fork`, `#HangingPiece`, `#Check`, `#Castling`, `#Development`.
  - Stockfish coach commentary generation explaining move consequences, tactical targets, and engine recommendations.
  - CAPS accuracy calculation for White and Black.
- [backend/app/api/routes.py](file:///Users/clementfranklin/Documents/chess-coach/backend/app/api/routes.py): REST routes (`/api/health`, `/api/player/{username}/profile`, `/api/player/{username}/games`, `/api/game/fetch-by-url`, `/api/game/analyze`, `/api/game/analyze-position`).
- [backend/tests/test_api.py](file:///Users/clementfranklin/Documents/chess-coach/backend/tests/test_api.py): Automated test suite with Pytest.

### 2. Frontend (`frontend/`)
- [frontend/src/App.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/App.tsx): Main application state, auto-play timer, keyboard hotkeys (Left/Right arrows, Space, Home/End), material count calculator, and responsive two-column layout.
- [frontend/src/components/ChessboardView.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/ChessboardView.tsx): Board powered by `react-chessboard` with dual arrow rendering:
  - **Stockfish recommendation arrow**: Vibrant green (`#22c55e`).
  - **Played move arrow**: Color-coded by classification (Cyan for Brilliant, Green for Best, Yellow for Inaccuracy, Orange for Mistake, Red for Blunder).
  - From/to highlighted squares and board flip control.
- [frontend/src/components/EvalBar.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/EvalBar.tsx): Dynamic vertical evaluation bar showing White vs Black advantage (+/- score or mate) with smooth transitions.
- [frontend/src/components/StockfishCoachPanel.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/StockfishCoachPanel.tsx): Current move card displaying classification badge, played move vs Stockfish suggested move, score delta, coach commentary, tactical tags, and principal variation line.
- [frontend/src/components/MatchSearch.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/MatchSearch.tsx): Dual search tabs (Search by Player Username with recent matches list, Match Link URL input, Raw PGN paste, and sample demo games).
- [frontend/src/components/PlayerHeader.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/PlayerHeader.tsx): Player avatar, username, rating, captured pieces tally, and material score difference (+1, +3).
- [frontend/src/components/MoveList.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/MoveList.tsx): Scrollable move table with classification badges and auto-scroll to the active move.
- [frontend/src/components/GameReviewSummary.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/GameReviewSummary.tsx): Overall White and Black accuracy percentages and classification counts breakdown.
- [frontend/src/components/AdvantageChart.tsx](file:///Users/clementfranklin/Documents/chess-coach/frontend/src/components/AdvantageChart.tsx): Interactive evaluation flow graph across all plies.

---

## 🧪 Validation & Test Results

### 1. Automated Backend Tests
Ran `PYTHONPATH=. .venv/bin/pytest tests/test_api.py -v`:
- `test_health`: PASSED (Stockfish 19 engine detected and active)
- `test_analyze_position`: PASSED (Stockfish evaluated starting position FEN)
- `test_analyze_game`: PASSED (Evaluated 4-move miniature with blunder & checkmate, generated move classifications and coach notes)
- `test_chesscom_profile`: PASSED (Retrieved player profile for Hikaru)
- `test_chesscom_recent_games`: PASSED (Retrieved recent matches)

### 2. End-to-End Live Match Analysis
Tested real live Chess.com game URL `https://www.chess.com/game/live/184727190848` (`Hikaru vs mightysmasher`):
- **Game Info**: Live Chess 3+0 Blitz, ECO E62 (King's Indian Defense)
- **Plies Evaluated**: 109 plies
- **White Accuracy**: 96.5%
- **Black Accuracy**: 93.2%
- **Engine Performance**: Evaluated every move and produced classifications, suggestions, and tactical commentary in ~14 seconds.

### 3. Frontend Build Verification
Ran `npm run build --prefix frontend`:
- Built in 2.87s with 0 errors or warnings.
- Output assets generated cleanly in `frontend/dist/`.

---

## 🚀 How to Run

Run both backend and frontend with a single command from the project root:

```bash
./start.sh
```

- **Frontend Web App**: [http://localhost:5173](http://localhost:5173)
- **FastAPI Interactive Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
