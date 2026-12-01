# CineMate AI — Personalized Movie Recommendation Agent

Full-stack AI-powered movie recommendation web application built with React, Vite, Tailwind CSS, FastAPI, SQLite/SQLAlchemy, scikit-learn, and optional Google Gemini integration.

## Implemented Features

- **Authentication**: User registration, login, and JWT-like HMAC-SHA256 bearer authentication (`/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/me`).
- **Movie Catalog & Search**: Browse movies, trending, popular, genre filtering, keyword search, and movie detail views (`/api/v1/movies/`).
- **Hybrid & Content-Based Recommendations**:
  - TF-IDF + cosine similarity (`ContentBasedRecommender`) over movie titles, genres, and overviews.
  - TruncatedSVD collaborative scoring (`backend/app/collaborative/predictor.py`) combined with content scores via `HybridRecommender` (`HYBRID_ALPHA`, default `0.6`).
  - Automatic exclusion of rated, watched, and disliked movies.
- **Watched Status & Feedback**:
  - Mark/unmark movies as watched (`/api/v1/watched/`), view watched history on `/profile`, rate 1–5 stars (`/api/v1/ratings/`), like/dislike (`/api/v1/interactions/`), and manage watchlist (`/api/v1/watchlist/`).
- **Mood-Based Recommendations**:
  - Mood detection from text or explicit selection across 10 moods (`happy`, `sad`, `relaxed`, `romantic`, `adventurous`, `excited`, `stressed`, `curious`, `thoughtful`, `suspenseful`) via `GET /api/v1/moods` and `POST/GET /api/v1/recommendations/mood`.
  - Integrated `MoodSelector` widget on the Dashboard.
- **AI Conversational Agent & `/chat` Page**:
  - `POST /api/v1/agent/chat`, `GET /api/v1/agent/conversations`, and `GET /api/v1/agent/conversations/{id}` backed by SQLite conversation history (`Conversation`, `Message`), deterministic + optional Gemini (`GEMINI_API_KEY`) intent extraction, and real DB-grounded recommendation tools.
  - Dedicated React `/chat` page with message bubbles, suggested prompts, persistent conversation memory, retry handling, and movie recommendation cards.

## Quick Start

### Backend
```powershell
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- Health check: `http://127.0.0.1:8000/health`
- API docs: `http://127.0.0.1:8000/api/v1/docs`

Optional environment variables in `backend/.env`:
- `SECRET_KEY` (default provided for local dev)
- `DATABASE_URL` (defaults to `sqlite:///backend/data/app.db`)
- `GEMINI_API_KEY` (optional; deterministic fallback runs if omitted)
- `TMDB_API_KEY` (optional; fallback poster asset is used when absent)

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
- Dev UI: `http://127.0.0.1:5500/`
- Production build: `npm run build`

## Testing

```powershell
# Backend tests (16 tests)
python -m pytest backend\tests -v

# Frontend tests (5 tests)
npm --prefix frontend test
```
