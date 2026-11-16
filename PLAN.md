# Implementation Plan: Pure Stockfish Chess Evaluator & Review Platform

Build a full-stack Chess Evaluator web application powered **strictly by the Stockfish chess engine** (no external AI/LLMs). Users can search Chess.com matches by player username or direct game link, review games move-by-move on an interactive chessboard, view Stockfish's suggested move at every turn, read engine-derived tactical commentary, and inspect principal variations (PV) and move classifications.

## Goal Description
Provide an authentic, high-speed Chess.com Game Review experience driven purely by the **Stockfish Engine**:
1. **Search & Game Fetching**: Find matches by entering a Chess.com player username (browse recent games) or pasting any Chess.com match URL (`chess.com/game/live/...` or `chess.com/game/daily/...`) or raw PGN.
2. **Move-by-Move Review**: Step through all game moves with an interactive chessboard, move list, captured piece tally, and dynamic evaluation bar.
3. **Stockfish Evaluation & Suggested Move**: For every move, compute Stockfish's exact evaluation score (+/- cp or mate-in-N), best move, and principal variation (PV) continuation line.
4. **Engine Move Classification**: Categorize every move into official categories (**Brilliant**, **Great**, **Best**, **Excellent**, **Good**, **Book**, **Inaccuracy**, **Mistake**, **Blunder**, **Miss**) based on Centipawn Loss (CPL) and win probability shifts.
5. **Stockfish Coach Commentary**: Generate concrete tactical and positional commentary derived directly from Stockfish engine evaluations and board heuristics (tactical threats, hanging pieces, missed tactics, forks, pins, and continuation lines).

```mermaid
flowchart TD
    subgraph Frontend["Frontend (React + Vite + Tailwind + Chessboard)"]
        UI["Match Search / Link Input"] --> Board["Interactive Chessboard + Arrows"]
        Board --> EvalBar["Dynamic Eval Bar"]
        Board --> MoveNav["Move Navigation & History"]
        Board --> CoachCard["Stockfish Coach Panel (Best Move, CPL, PV, Badges)"]
        Board --> AccuracyCard["Stockfish Accuracy & Move Breakdown"]
    end

    subgraph Backend["Backend (FastAPI + Python-Chess + Stockfish UCI)"]
        API["FastAPI API Endpoints"] --> ChessComSvc["Chess.com REST & Callback Client"]
        API --> StockfishEngine["Stockfish UCI Engine Controller"]
        API --> MoveClassifier["CPL & Win% Move Classifier"]
        API --> EngineCommentary["Stockfish Tactical Commentary Generator"]
    end

    UI -->|"Fetch Game / Profile"| API
    Board -->|"Evaluate Game / Position"| API
    ChessComSvc -->|"Public API & Live Callbacks"| ChessCom["Chess.com Public APIs"]
    StockfishEngine -->|"UCI Protocol (depth 14-18)"| SF["Stockfish Binary (/opt/homebrew/bin/stockfish)"]
```

---

## User Review Required

> [!IMPORTANT]
> **Pure Stockfish Architecture**:
> No AI/LLM models or external AI APIs will be used. All move suggestions, evaluations, accuracy scores, and commentary are calculated deterministically by Stockfish UCI engine and board analysis algorithms.

> [!TIP]
> **Stockfish Engine Installation**:
> The backend will automatically use the Stockfish binary installed via Homebrew (`/opt/homebrew/bin/stockfish`). We will install Stockfish during backend setup to ensure top engine performance.

---

## Open Questions

None remaining. Requirements are clear:
- Backend: FastAPI (Python 3)
- Frontend: React + Vite + TypeScript + Tailwind CSS
- Engine: Pure Stockfish (no AI coach)

---

## Proposed Changes

### 1. Backend: FastAPI & Stockfish Engine Service

Create the backend in `backend/`:

#### [NEW] `backend/requirements.txt`
Dependencies:
```text
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
python-chess>=1.999
httpx>=0.27.0
pydantic>=2.7.0
pytest>=8.0.0
```

#### [NEW] `backend/app/models/schemas.py`
Pydantic schemas:
- `GameSearchResult`: White & Black usernames, ratings, result, date, time control, URL, PGN.
- `PlayerProfile`: Username, avatar, title, status, ratings (rapid, blitz, bullet).
- `FetchGameRequest`: URL or PGN string.
- `MoveEvaluation`:
  - `ply`: Move number in half-moves.
  - `san`: Played move in SAN (e.g., `Nf3`).
  - `uci`: Played move in UCI (e.g., `g1f3`).
  - `fen`: Board FEN before move.
  - `fen_after`: Board FEN after move.
  - `player`: `'white'` or `'black'`.
  - `score`: Engine score in centipawns or mate string (e.g., `+120` or `M2`).
  - `win_percent`: Player's win probability (0.0 to 100.0%).
  - `classification`: `BRILLIANT`, `GREAT`, `BEST`, `EXCELLENT`, `GOOD`, `BOOK`, `INACCURACY`, `MISTAKE`, `BLUNDER`, `MISS`.
  - `suggested_move_san`: Engine recommended move (e.g., `d4`).
  - `suggested_move_uci`: Engine recommended move UCI (e.g., `d2d4`).
  - `suggested_score`: Best move score.
  - `pv`: Principal variation line (continuation moves).
  - `commentary`: Stockfish-derived tactical explanation of the move.
  - `tactical_tags`: Tags like `#Fork`, `#HangingPiece`, `#Pin`, `#MissedMate`, `#Check`, `#Castling`.
- `GameAnalysisResponse`:
  - `game_info`: Event, Date, White, Black, Result, Eco.
  - `white_accuracy`: Accuracy % (0 to 100).
  - `black_accuracy`: Accuracy % (0 to 100).
  - `moves`: List of `MoveEvaluation`.
  - `classifications_summary`: Counts of each classification for White and Black.
  - `eval_curve`: Array of evaluations for graphing.

#### [NEW] `backend/app/services/chesscom_service.py`
- `get_player_profile(username: str)`: Fetches avatar, title, ratings from `https://api.chess.com/pub/player/{username}`.
- `get_player_recent_games(username: str, limit: int = 20)`: Fetches recent games archives, extracts matches with player colors, results, ratings, time control, and URLs.
- `get_game_by_url(url: str)`:
  - Parses live URLs (`chess.com/game/live/{id}`) and daily URLs (`chess.com/game/daily/{id}`).
  - Calls `https://www.chess.com/callback/live/game/{id}` for metadata and headers.
  - Retrieves the full standard PGN from the corresponding monthly archive.
  - Supports raw PGN input directly.

#### [NEW] `backend/app/services/stockfish_service.py`
- Manages Stockfish UCI engine lifecycle (`chess.engine.SimpleEngine`).
- Auto-detects binary in `/opt/homebrew/bin/stockfish`, `/usr/local/bin/stockfish`, or `stockfish`.
- Evaluates positions with configurable depth (default depth 15 for fast yet deep evaluation).
- Extracts top move, eval score (normalized centipawns / mate), and PV (principal variation).

#### [NEW] `backend/app/services/evaluator_service.py`
- Parses complete PGN into sequential moves and board states.
- Calculates win probability using the standard formula:
  $$P(\text{win}) = 50 + 50 \times \left(\frac{2}{1 + e^{-0.00368208 \times \text{cp}}} - 1\right)$$
- Computes Centipawn Loss (CPL) and win probability loss:
  $$\Delta P = P_{\text{best}} - P_{\text{played}}$$
- Assigns move classifications:
  - **Best**: Played move matches Stockfish best move or $\Delta P == 0$.
  - **Excellent**: $\Delta P < 2\%$ and $CPL < 20$.
  - **Good**: $\Delta P < 5\%$.
  - **Inaccuracy**: $5\% \le \Delta P < 12\%$.
  - **Mistake**: $12\% \le \Delta P < 22\%$.
  - **Blunder**: $\Delta P \ge 22\%$ or immediate loss of major material without compensation.
  - **Miss**: Overlooked an opponent's blunder or missed a tactical win/mate.
  - **Brilliant**: Sound piece sacrifice leading to decisive advantage.
  - **Book**: Move recognized in standard opening ECO book.
- Generates Stockfish-driven commentary:
  - Details what the move did (captures, checks, pawn breaks, king safety).
  - Flags concrete tactical themes (hanging piece, fork, pin, skewer, discovered attack, tempo loss).
  - Explicitly states Stockfish's suggested move, score delta, and what the engine line achieves.
- Calculates overall White & Black accuracy percentages.

#### [NEW] `backend/app/api/routes.py`
- `GET /api/player/{username}/profile`
- `GET /api/player/{username}/games`
- `POST /api/game/fetch-by-url`
- `POST /api/game/analyze`
- `POST /api/game/analyze-position`
- `GET /api/health` (reports Stockfish engine status and version)

#### [NEW] `backend/app/main.py`
FastAPI app configuration with CORS and route mounting.

---

### 2. Frontend: React + Vite + TypeScript + Tailwind CSS

Create frontend in `frontend/`:

#### [NEW] `frontend/package.json` & Configs
- Vite + React + TypeScript + Tailwind CSS.
- `react-chessboard` for smooth board interactions, piece drag & drop, and custom SVG arrows.
- `chess.js` for legal move validation and FEN synchronization.
- `lucide-react` for icons.

#### [NEW] `frontend/src/components/MatchSearch.tsx`
- Search bar supporting:
  - Chess.com username search (renders list of recent matches with win/loss badges and opponent ratings).
  - Chess.com match URL input (`https://www.chess.com/game/live/...`).
  - Raw PGN input paste modal.
- Quick demo match buttons (e.g., Hikaru vs Magnus, Blitz miniatures).

#### [NEW] `frontend/src/components/ChessboardView.tsx`
- Visual chessboard with:
  - **Suggested move arrow** (bright green SVG arrow indicating Stockfish's recommendation).
  - **Played move arrow** (color-coded by classification: Red for Blunder, Orange for Mistake, Yellow for Inaccuracy, Cyan for Brilliant, Green for Best).
  - From/to square highlights.
  - Board orientation toggle (flip White / Black).
  - Captured pieces tally with material difference counter (+1, +3, etc.).

#### [NEW] `frontend/src/components/EvalBar.tsx`
- Sleek vertical evaluation bar dynamically reflecting Stockfish eval (+3.2, -1.5, M2).

#### [NEW] `frontend/src/components/StockfishCoachPanel.tsx`
- **Move Classification Banner**: Badge with icon (e.g. `Blunder ??`, `Best Move ★`, `Inaccuracy ?!`).
- **Engine Comparison**:
  - Played move: `14... Be6?` (Eval: `-2.4`).
  - Stockfish suggested: `14... Nxd4!` (Eval: `+0.8`).
- **Stockfish Tactical Explanation**: Detailed tactical explanation of the difference and consequences.
- **Stockfish Continuation (PV)**: Shows the next 3–5 engine moves.
- **Tactical Theme Tags**: `#HangingPiece`, `#TacticalFork`, `#KingSafety`.
- **Playback Controls**: Step back, step forward, jump to start, jump to end, auto-play speed controls, and keyboard navigation (Left/Right arrows).

#### [NEW] `frontend/src/components/MoveList.tsx`
- Chess.com-style move review table.
- Each move numbered with its SAN and classification badge.
- Active move highlighted, auto-scrolls with navigation.
- Clicking any move jumps the board and engine evaluation to that position.

#### [NEW] `frontend/src/components/GameReviewSummary.tsx`
- Player accuracy ratings (e.g. White: 87.2%, Black: 71.4%).
- Move classification counts comparison table (Brilliant, Great, Best, Excellent, Good, Book, Inaccuracy, Mistake, Blunder, Miss).

#### [NEW] `frontend/src/components/AdvantageChart.tsx`
- Interactive evaluation line chart tracking the flow of the match.
- Hovering or clicking points highlights turning points and blunders.

---

## Verification Plan

### Automated Tests
1. **Backend Tests (`backend/tests/test_api.py`)**:
   - Stockfish engine detection and UCI communication test.
   - PGN parsing & full game evaluation test (verifying best move, centipawn score, classification, and commentary).
   - Chess.com player profile and games retrieval test.
   - Chess.com match link resolver test.
   - Command: `cd backend && pytest`
2. **Frontend Build Verification**:
   - TypeScript compilation and Vite build test.
   - Command: `cd frontend && npm run build`

### Manual Verification
1. **Username Search**:
   - Enter `hikaru`, view recent games list, click a match.
   - Verify game loads with correct player avatars, ratings, and result.
2. **Game URL Search**:
   - Paste a live match link (e.g. `https://www.chess.com/game/live/184727190848`).
   - Verify game PGN is loaded and Stockfish begins evaluation.
3. **Stockfish Review & Commentary**:
   - Navigate moves with Left/Right arrows.
   - Check that the green suggested move arrow and colored played move arrow appear on the board.
   - Check Stockfish evaluation bar updates smoothly.
   - Check that the Stockfish Coach panel displays move classification, suggested move, PV continuation, and tactical explanation.
4. **Accuracy & Move Breakdown**:
   - Verify White & Black accuracy percentages and summary table match the game's quality.
