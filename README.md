# Chess Coach & Evaluator for Chess.com

A full-stack Chess Evaluator and Review platform powered by the **Stockfish 19 UCI chess engine**. Search matches by Chess.com player username or game link, review every move on an interactive board with dynamic evaluation bars, view Stockfish's suggested move at every step, and inspect detailed tactical coach commentary.

![Chess Coach Review](https://images.chesscomfiles.com/uploads/v1/user/15448422.88c010c1.200x200o.3c5619f5441e.png)

---

## ✨ Features

- **Match Finder**:
  - **Player Search**: Look up any Chess.com user (e.g. `hikaru`, `magnuscarlsen`, `gothamchess`) and browse recent matches with player ratings, results, and time controls.
  - **Match Link Resolver**: Directly paste any Chess.com live match URL (`https://www.chess.com/game/live/...`) or daily game URL.
  - **Raw PGN**: Paste any standard PGN format for immediate review.
- **Stockfish Move-by-Move Review**:
  - Interactive board (`react-chessboard`) with smooth piece positioning and board flipping.
  - **Stockfish Suggested Move**: Vibrant green visual arrow indicating the engine's optimal move.
  - **Played Move Arrow**: Color-coded arrow corresponding to move classification (Red = Blunder, Orange = Mistake, Yellow = Inaccuracy, Cyan = Brilliant, Green = Best).
  - Dynamic **Evaluation Bar**: Real-time advantage score (+/- cp, M3) and win-chance percentage.
- **Move Classifications (CAPS)**:
  - Categorizes every ply into **Brilliant (!!)**, **Great (!)</strong>, **Best (★)**, **Excellent**, **Good**, **Book (📖)**, **Inaccuracy (?!)**, **Mistake (?)**, **Blunder (??)**, and **Miss (✕)**.
- **Stockfish Coach Commentary**:
  - Detailed explanation of what the played move accomplished, what weaknesses it introduced, and why the engine recommends the suggested move.
  - Tactical theme badges: `#Fork`, `#HangingPiece`, `#Check`, `#Castling`, `#Development`.
  - Principal Variation (PV) continuation moves.
- **Game Review Summary & Advantage Chart**:
  - White & Black overall accuracy percentages (0–100%).
  - Move classification breakdown counts comparison.
  - Interactive Evaluation Flow chart across all moves.

---

## 🛠️ Tech Stack

- **Backend**:
  - **FastAPI** (Python 3)
  - **Stockfish 19 UCI Engine** via `python-chess`
  - **HTTPX** for asynchronous Chess.com REST & callback APIs
  - **Pydantic v2** for schemas and typing
- **Frontend**:
  - **React 19 + TypeScript + Vite**
  - **Tailwind CSS** with dark Chess.com theme
  - **react-chessboard** & **chess.js**
  - **Lucide React** icons

---

## 🚀 Quick Start

### 1. Prerequisites
- **Node.js** (v18+)
- **Python** (v3.9+)
- **Stockfish** (Installed via `brew install stockfish`)

### 2. Run Both Frontend & Backend with One Command
```bash
./start.sh
```
- Open **Frontend**: [http://localhost:5173](http://localhost:5173)
- Open **API Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 🧪 Running Tests

### Backend Tests
```bash
cd backend
PYTHONPATH=. .venv/bin/pytest tests/test_api.py -v
```

### Frontend Build Test
```bash
cd frontend
npm run build
```

---

## 🌐 Deploying Monorepo (Railway & Vercel)

This repository is organized as a unified monorepo with `backend/` and `frontend/` directories:

### 1. Railway (FastAPI Backend + Stockfish)
1. In [Railway](https://railway.app), create a new project and select **Deploy from GitHub repo** -> `chess-coach`.
2. Go to **Settings** -> **General**:
   - Set **Root Directory**: `/backend`
3. Railway automatically detects `backend/Dockerfile` and installs Stockfish with Python 3.11.
4. Set health check path to `/api/health` (configured automatically via `backend/railway.json`).
5. Copy your deployed Railway public domain (e.g., `https://chess-coach-backend.up.railway.app`).

### 2. Vercel (React Vite Frontend)
1. In [Vercel](https://vercel.com), add a new project and select `chess-coach`.
2. In Project Settings:
   - Set **Framework Preset**: `Vite`
   - Set **Root Directory**: `frontend`
   - Set **Build Command**: `npm run build`
   - Set **Output Directory**: `dist`
3. Under **Environment Variables**:
   - `VITE_API_URL`: Your Railway backend URL (e.g. `https://chess-coach-backend.up.railway.app`)
4. Click **Deploy**.

