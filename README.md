# BountyCode 🚀

AI-powered placement preparation platform with comprehensive features for job seekers.

## ✨ Features

- **AI-Powered Interview Prep**: Generate role-specific questions with company insights
- **Resume Analysis**: ATS-optimized resume feedback and suggestions
- **Coding Challenges**: Topic-based coding problems with hints and solutions
- **Aptitude Tests**: Category-based aptitude questions with explanations
- **System Design**: Practice system design problems
- **Cover Letter Generation**: AI-generated cover letters tailored to job descriptions
- **Gamification**: XP, levels, and leaderboards to track progress
- **Placement Prediction**: ML-based placement probability predictions
- **Multi-Tier Plans**: Free, Premium, Pro, and Enterprise plans

## 🏗️ Technology Stack

### Backend
- **Framework**: FastAPI (Python 3.12)
- **Database**: Supabase PostgreSQL via SQLAlchemy async and asyncpg
- **Cache**: Redis (optional, falls back to in-memory)
- **AI**: OpenRouter API with multiple model fallbacks
- **Auth**: JWT with HTTP-only cookies
- **Rate Limiting**: In-memory with Redis support
- **Payment**: PayPal integration

### Frontend
- **Framework**: React with Vite
- **Styling**: Modern CSS with responsive design
- **State Management**: React Context API

## 📋 Prerequisites

- Python 3.11+
- Node.js 18+
- A dedicated development Supabase/PostgreSQL database
- Redis (optional)

## 🚀 Quick Start

### Backend

```bash
cd backend
python -m venv .venv
# Activate the virtual environment for your OS.
pip install -r requirements.txt -r requirements-dev.txt
# Copy .env.example to .env; configure a development SUPABASE_DB_URL and JWT_SECRET.
uvicorn app.main:app --reload --port 8000
```

Use a separate development database. Never reset or run unreviewed migrations against production. See docs/LAUNCH_DATABASE_RECONCILIATION.md for deployment schema history.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Open the Vite URL and verify the backend at /api/v1/health/ready.
Production uses Cloudflare Pages, Render and Supabase PostgreSQL; the compiler is a separate service. Docker Compose is not required.
