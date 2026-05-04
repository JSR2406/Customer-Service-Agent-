# 🕶️ SunStore AI Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat&logo=next.js)](https://nextjs.org/)
[![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat&logo=supabase)](https://supabase.com/)

**SunStore AI** is a premium, hyper-modern customer service agent designed for high-end sunglasses retailers. Powered by advanced AI logic and a sleek React interface, it handles everything from product discovery to complex transactions through a natural chat interface.

![SunStore Mockup](docs/sunstore_mockup.png)

## ✨ Features

- **🗣️ Conversational AI**: A friendly agent named "Sunny" that remembers customer preferences and handles inquiries with empathy.
- **💻 Code-as-Action**: The agent generates and executes Python code against a TinyDB/Supabase backend to perform real-time inventory checks and transactions.
- **📦 Live Catalog**: A dynamic sidebar showing real-time product availability, styles, and pricing.
- **💳 Transaction Management**: Support for purchases, returns, and history tracking directly within the chat.
- **🚀 Hybrid Backend**: Seamlessly transitions from local development (TinyDB) to production-scale infrastructure (Supabase/PostgreSQL).
- **🎨 Premium UI**: Hyper-modern interface built with Framer Motion, Glassmorphism, and Tailwind CSS 4.

## 🛠️ Tech Stack

### Frontend
- **Framework**: Next.js 16 (App Router)
- **Library**: React 19
- **Styling**: Tailwind CSS 4
- **Animations**: Framer Motion
- **Icons**: Lucide React

### Backend
- **Framework**: FastAPI (Python)
- **AI Models**: Google Gemini 2.0 Flash / GPT-4o (via OpenRouter)
- **Database**: Supabase (Postgres) & TinyDB (Local)
- **Authentication**: Supabase Auth

## 🏗️ Architecture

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
- Supabase Project (URL & Service Role Key)

### 1. Clone the Repository
```bash
git clone https://github.com/JSR2406/Customer-Service-Agent-.git
cd Customer-Service-Agent-
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Add your keys
uvicorn app.main:app --reload --port 8001
```

### 3. Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env.local  # Add your keys
npm run dev -- --port 3002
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
