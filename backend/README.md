# Chess Coach Backend (FastAPI + Stockfish)

FastAPI backend powered by Stockfish 19 UCI chess engine. Provides Chess.com game fetching, move-by-move Stockfish evaluations, accuracy calculations, and coach commentary.

---

## 🚀 Deploying to Railway (Recommended)

Railway runs Docker containers natively, keeps the Stockfish process in memory, and has no cold starts.

### Steps:
1. Push this repository to GitHub (e.g. `your-username/chess-coach-backend`).
2. Go to [Railway Dashboard](https://railway.com/new).
3. Select **Deploy from GitHub repo**.
4. Choose your `chess-coach-backend` repository.
5. Railway will automatically detect the `Dockerfile` and `railway.json`.
6. Once deployed:
   - Go to your service's **Settings** tab.
   - Under **Networking** / **Public Networking**, click **Generate Domain**.
   - You will get a live URL like: `https://chess-coach-backend-production.up.railway.app`
7. Copy this URL and set it as `VITE_API_URL` in your Vercel frontend!

---

## 🚀 Deploying to Render

1. Go to [Render Dashboard](https://dashboard.render.com).
2. Click **New +** -> **Web Service**.
3. Connect your GitHub repository `chess-coach-backend`.
4. Select **Docker** environment.
5. Set Plan to **Free** and click **Create Web Service**.

---

## 💻 Local Development

### 1. Install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Make sure Stockfish is installed locally
On macOS:
```bash
brew install stockfish
```

### 3. Run server
```bash
python run.py
```
Backend runs at [http://localhost:8000](http://localhost:8000).
Swagger docs at [http://localhost:8000/docs](http://localhost:8000/docs).
