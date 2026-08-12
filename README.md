# 🕶️ SunStore AI Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat&logo=next.js)](https://nextjs.org/)
[![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat&logo=supabase)](https://supabase.com/)
[![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat&logo=vercel)](https://vercel.com/)

**SunStore AI** is a premium, hyper-modern customer service agent designed for high-end sunglasses retailers. Powered by advanced AI logic and a sleek React interface, it handles everything from product discovery to complex transactions through a natural chat interface.

### 🌐 Live Deployment
- **Frontend (Store Interface)**: [https://sunstore.ai](https://sunstore.ai)
- **Backend (API Service)**: [https://backend-theta-six-44.vercel.app](https://backend-theta-six-44.vercel.app) *(Note: Vercel Python runtime has limited ASGI support. For production, deploy backend to Railway/Render/Fly.io)*

![SunStore Mockup](docs/sunstore_mockup.png)

## ✨ Key Features

- **🗣️ Conversational AI (Sunny)**: A friendly, empathetic agent that remembers your name and preferences.
- **🤖 Decision Engine**: Advanced intent classification for purchase, search, returns, and recommendations.
- **💻 Code-as-Action**: The agent dynamically generates and executes Python code for real-time inventory and transaction management.
- **📦 Live Product Catalog**: Real-time sync with Supabase for the latest stock levels and pricing.
- **💳 Full Transaction Flow**: Handles the entire lifecycle from "browsing" to "buying" and "returning".
- **🧠 Persistent Memory**: Remembers context across the session to provide personalized assistance.
- **🔐 Authentication**: Demo mode, email/password registration, and JWT-based sessions.
- **📊 Monitoring**: Built-in metrics endpoint for observability.

## 🛠️ Tech Stack

### Frontend
- **Framework**: Next.js 16 (App Router)
- **Library**: React 19
- **Styling**: Tailwind CSS 4
- **Animations**: Framer Motion
- **Icons**: Lucide React
- **Deployment**: Vercel

### Backend
- **Framework**: FastAPI (Python)
- **AI Engine**: Google Gemini 2.0 Flash / Llama 3.1 8B (via OpenRouter)
- **Database**: Supabase (PostgreSQL) & TinyDB (Local Development)
- **Authentication**: JWT with secure cookies
- **Deployment**: Local uvicorn / Railway / Render / Fly.io (Vercel has limited ASGI support)

## 🏗️ Architecture

### Intelligence Layer
- **Intent Classifier**: Uses regex and LLM pattern matching to route requests (Search, Purchase, History, etc.).
- **Entity Extractor**: Automatically pulls quantities, item names, and customer preferences from natural language.
- **Decision Engine**: Validates business logic (stock availability, budget constraints) before any mutation.

### Data Layer
- **Hybrid Storage**: Uses TinyDB for ultra-fast local state and Supabase for persistent production data.
- **Schema**:
    - `inventory`: Product details, stock levels, and pricing.
    - `transactions`: Complete ledger of all customer interactions and purchases.
    - `users`: Customer accounts with demo mode support.

```mermaid
graph TD
    User([User]) <--> Frontend[Next.js Frontend]
    Frontend <--> Backend[FastAPI Backend]
    Backend <--> AI[AI Engine - OpenRouter]
    Backend <--> DB[(Supabase / TinyDB)]
    AI -- Generates Action Code --> Backend
    Backend -- Executes Code --> DB
```

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Node.js 20+
- OpenRouter API Key
- Supabase Credentials (for production database)

### 1. Installation
```bash
git clone https://github.com/JSR2406/Customer-Service-Agent-.git
cd Customer-Service-Agent-
```

### 2. Environment Configuration

**Backend:**
```bash
cd backend
cp .env.example .env
# Edit .env with your keys
```

**Frontend:**
```bash
cd frontend
cp .env.example .env.local
# Edit .env.local with your API URL
```

### 3. Local Development

**Backend:**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev -- --port 3002
```

Open `http://localhost:3002` in your browser.

### 4. Production Deployment

**Frontend (Vercel):**
```bash
cd frontend
vercel deploy --prod
```

**Backend (Railway/Render/Fly.io - Recommended for ASGI):**
```bash
# Example for Railway
railway login
railway init
railway up

# Or use the provided Dockerfile
docker build -t sunstore-backend .
docker run -p 8000:8000 sunstore-backend
```

## 📝 Usage

1. Open the store interface at `http://localhost:3002` (local) or [https://sunstore.ai](https://sunstore.ai) (production).
2. Choose **Demo Mode** for instant access, or **Sign Up** for a persistent account.
3. Chat with **Sunny** about the latest sunglasses styles.
4. Try saying: *"I'm looking for some premium Aviators under $150."*
5. Complete a purchase: *"I want to buy the Gold Classics."*

## 🧪 Testing

```bash
# Backend tests
cd backend
python -m pytest tests/ -v

# Frontend type check
cd frontend
npm run lint
npx tsc --noEmit
```

## 📊 Monitoring

- **Metrics endpoint**: `GET /metrics` (backend)
- **Health check**: `GET /health` (backend)
- **Vercel Analytics**: Enabled on frontend

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.

---

Built with ❤️ by [JSR2406](https://github.com/JSR2406)