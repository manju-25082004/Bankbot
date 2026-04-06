# 🏦 NovaMind — Bilingual AI Banking Assistant

A production-ready, voice-enabled AI banking assistant supporting **Tamil (ta-IN)** and **English (en-IN)**.
Built with FastAPI, RAG pipeline (FAISS + multilingual sentence-transformers), and Web Speech API.

---

## 📁 Project Structure

```
banking-assistant/
├── backend/
│   ├── main.py                          # FastAPI entry point
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── api/
│       │   └── routes.py               # /chat, /history, /health
│       ├── core/
│       │   ├── config.py               # Settings (env-driven)
│       │   └── database.py             # SQLAlchemy + PostgreSQL
│       ├── models/
│       │   └── schemas.py              # Pydantic request/response models
│       ├── services/
│       │   ├── rag_service.py          # RAG pipeline (FAISS + sentence-transformers)
│       │   ├── tts_service.py          # gTTS voice synthesis
│       │   └── history_service.py      # Chat history CRUD
│       └── data/
│           ├── banking_knowledge.json  # Bilingual banking dataset (EN + TA)
│           ├── faiss_index             # Auto-generated on first run
│           └── faiss_index.pkl
│
└── frontend/
    ├── index.html                       # Main HTML
    ├── css/
    │   └── style.css                   # Complete UI styles
    └── js/
        └── app.js                      # Voice input, chat, TTS logic
```

---

## ⚙️ Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.10+ | python.org |
| PostgreSQL | 14+ | postgresql.org |
| Node / npm | Not required | — |
| Chrome | Latest | Required for Web Speech API |

---

## 🚀 Local Setup — Step by Step

### Step 1 — Clone & Enter Project

```bash
cd banking-assistant/backend
```

### Step 2 — Create Virtual Environment

```bash
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

> ⏳ First install downloads ~2GB of models (sentence-transformers, flan-t5). Subsequent runs use cache.

### Step 4 — Set Up PostgreSQL

```sql
-- In psql or pgAdmin
CREATE DATABASE banking_assistant;
CREATE USER postgres WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE banking_assistant TO postgres;
```

### Step 5 — Configure Environment

```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials
```

Minimal `.env`:
```
POSTGRES_PASSWORD=your_password
DEBUG=true
```

### Step 6 — Start Backend

```bash
cd banking-assistant/backend
python main.py
```

Expected output:
```
🚀 Starting NovaMind Banking Assistant...
✅ Database tables initialized.
📚 Initializing RAG service...
  📖 Loaded 30 knowledge entries.
  🤖 Loading embedding model: paraphrase-multilingual-MiniLM-L12-v2
  ✅ Embedding model loaded.
  🔨 Building FAISS index from knowledge base...
  ✅ FAISS index built and saved (30 vectors, dim=384).
✅ All services ready.
INFO: Uvicorn running on http://0.0.0.0:8000
```

### Step 7 — Open Frontend

Open `frontend/index.html` in **Chrome** (required for Web Speech API).

Or serve it:
```bash
# Python quick server
cd banking-assistant/frontend
python -m http.server 5500
# Open http://localhost:5500
```

---

## 🌐 API Reference

### `GET /api/health`
Check service status.
```json
{
  "status": "healthy",
  "rag_ready": true,
  "db_ready": true,
  "services": { "embedding_model": "...", "vector_db": "FAISS" }
}
```

### `POST /api/chat`
Send a message and get AI response with audio.

**Request:**
```json
{
  "session_id": "uuid-string",
  "message": "வீட்டுக் கடன் வட்டி விகிதம் என்ன?",
  "language": "ta-IN"
}
```

**Response:**
```json
{
  "session_id": "...",
  "message_id": "...",
  "user_message": "வீட்டுக் கடன் வட்டி விகிதம் என்ன?",
  "ai_response": "வீட்டுக் கடன் வட்டி விகிதம் 8.50% தொடங்கி...",
  "detected_language": "ta-IN",
  "selected_language": "ta-IN",
  "audio_base64": "<base64-mp3>",
  "sources": ["loans"],
  "timestamp": "2025-01-01T12:00:00"
}
```

### `GET /api/history?session_id=<id>`
Retrieve chat history for a session.

### `POST /api/session/new`
Generate a new session ID.

---

## 🗄️ Database Schema

```sql
-- chat_sessions
CREATE TABLE chat_sessions (
  id          VARCHAR(36) PRIMARY KEY,
  created_at  TIMESTAMP WITH TIME ZONE DEFAULT now(),
  language    VARCHAR(10) DEFAULT 'en-IN'
);

-- chat_messages
CREATE TABLE chat_messages (
  id                VARCHAR(36) PRIMARY KEY,
  session_id        VARCHAR(36) NOT NULL,
  role              VARCHAR(10) NOT NULL,      -- 'user' | 'assistant'
  content           TEXT NOT NULL,
  language          VARCHAR(10) NOT NULL,      -- 'en-IN' | 'ta-IN'
  detected_language VARCHAR(10),
  audio_url         VARCHAR(500),
  created_at        TIMESTAMP WITH TIME ZONE DEFAULT now()
);
CREATE INDEX idx_messages_session ON chat_messages(session_id);
```

---

## 🧠 RAG Pipeline Architecture

```
User Query
    │
    ▼
Language Detection (Unicode + langdetect)
    │
    ▼
Multilingual Embedding
(paraphrase-multilingual-MiniLM-L12-v2)
    │
    ▼
FAISS Semantic Search
(Top-4 relevant banking Q&A pairs)
    │
    ▼
Context Assembly
    │
    ▼
LLM Generation (google/flan-t5-base)
OR Template Fallback
    │
    ▼
gTTS Voice Synthesis
    │
    ▼
JSON Response + Base64 Audio
```

---

## 🔧 Customization

### Add More Banking Knowledge
Edit `backend/app/data/banking_knowledge.json` and **delete** `app/data/faiss_index*` to rebuild the index on next startup.

### Use Ollama (Local LLM) Instead of flan-t5
1. Install Ollama: `curl -fsSL https://ollama.com/install.sh | sh`
2. Pull a model: `ollama pull llama3.2:1b`
3. Set in `.env`: `LLM_PROVIDER=ollama`, `OLLAMA_MODEL=llama3.2:1b`

### Use MongoDB Instead of PostgreSQL
Set in `.env`: `DB_TYPE=mongodb`, `MONGO_URL=mongodb://localhost:27017`

---

## 🌍 Supported Languages

| Language | Code | Speech Recognition | TTS |
|----------|------|--------------------|-----|
| English (India) | `en-IN` | ✅ Chrome | ✅ gTTS |
| Tamil | `ta-IN` | ✅ Chrome | ✅ gTTS |

> **Note:** Web Speech API requires Chrome browser and microphone permission.

---

## 🔒 Security Notes for Production

1. Set `DEBUG=false` in `.env`
2. Restrict `ALLOWED_ORIGINS` to your domain
3. Add authentication (JWT recommended)
4. Use environment secrets for DB credentials
5. Enable HTTPS for microphone access

---

## 📦 Key Dependencies

| Package | Purpose |
|---------|---------|
| `fastapi` | REST API framework |
| `sentence-transformers` | Multilingual embeddings |
| `faiss-cpu` | Vector similarity search |
| `transformers` | LLM (flan-t5) |
| `gTTS` | Tamil + English TTS |
| `sqlalchemy[asyncio]` | Async PostgreSQL ORM |
| `asyncpg` | Async PostgreSQL driver |
| `langdetect` | Language detection |
