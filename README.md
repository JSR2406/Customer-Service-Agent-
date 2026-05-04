# 🕶️ SunStore AI Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat&logo=next.js)](https://nextjs.org/)
[![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat&logo=supabase)](https://supabase.com/)

**SunStore AI** is a premium, hyper-modern customer service agent designed for high-end sunglasses retailers. Powered by advanced AI logic and a sleek React interface, it handles everything from product discovery to complex transactions through a natural chat interface.

### 🌐 Live Deployment
- **Frontend (Store Interface)**: [https://frontend-damz5w57t-invicis-projects.vercel.app](https://frontend-damz5w57t-invicis-projects.vercel.app)
- **Backend (API Service)**: [https://backend-fyxdue19q-invicis-projects.vercel.app](https://backend-fyxdue19q-invicis-projects.vercel.app)

![SunStore Mockup](docs/sunstore_mockup.png)

## ✨ Key Features

- **🗣️ Conversational AI (Sunny)**: A friendly, empathetic agent that remembers your name and preferences.
- **🤖 Decision Engine**: Advanced intent classification for purchase, search, returns, and recommendations.
- **💻 Code-as-Action**: The agent dynamically generates and executes Python code for real-time inventory and transaction management.
- **📦 Live Product Catalog**: Real-time sync with Supabase for the latest stock levels and pricing.
- **💳 Full Transaction Flow**: Handles the entire lifecycle from "browsing" to "buying" and "returning".
- **🧠 Persistent Memory**: Remembers context across the session to provide personalized assistance.

## 🛠️ Tech Stack

### Frontend
- **Framework**: Next.js 16 (App Router)
- **Library**: React 19
- **Styling**: Tailwind CSS 4
- **Animations**: Framer Motion
- **Icons**: Lucide React

### Backend
- **Framework**: FastAPI (Python)
- **AI Engine**: Google Gemini 2.0 Flash / GPT-4o (via OpenRouter)
- **Database**: Supabase (PostgreSQL) & TinyDB (Local Development)
- **Execution**: Secure Python Sandbox for Action Execution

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

```mermaid
graph TD
    User([User]) <--> Frontend[Next.js Frontend]
    Frontend <--> Backend[FastAPI Backend]
    Backend <--> AI[AI Engine - Gemini/OpenRouter]
    Backend <--> DB[(Supabase / TinyDB)]
    AI -- Generates Action Code --> Backend
    Backend -- Executes Code --> DB
```

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Node.js 20+
- OpenRouter API Key
- Supabase Credentials

### 1. Installation
```bash
git clone https://github.com/JSR2406/Customer-Service-Agent-.git
cd Customer-Service-Agent-
```

### 2. Environment Configuration
Create a `.env` file in the `backend` and `frontend` directories:

**Backend:**
```env
OPENROUTER_API_KEY=your_key
SUPABASE_URL=your_url
SUPABASE_KEY=your_service_key
```

### 3. Local Development
```bash
# Backend
cd backend && uvicorn app.main:app --reload --port 8001

# Frontend
cd frontend && npm run dev -- --port 3002
```


## 📝 Usage

1. Open `http://localhost:3002` in your browser.
2. Chat with **Sunny** about the latest sunglasses styles.
3. Try saying: *"I'm looking for some premium Aviators under $150."*
4. Complete a purchase: *"I want to buy the Gold Classics."*

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.

---

Built with ❤️ by [JSR2406](https://github.com/JSR2406)
