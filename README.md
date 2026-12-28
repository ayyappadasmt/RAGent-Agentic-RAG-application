# RAGent: Agentic RAG for IT Support

RAGent answers IT support questions from a company knowledge base. It grades the retrieved evidence before answering, falls back to web search when the knowledge base is not enough, and says so when neither source is reliable.

## Features

- **Agentic workflow (LangGraph):** query routing, evidence grading, web fallback and a bounded query rewrite retry
- **Source transparency:** every answer is labelled with its source and includes an execution trace, with citations for knowledge base and web answers
- **Document ingestion:** PDF, DOCX, TXT and MD upload, protected by an admin key
- **Baseline guardrails:** input length limits, pattern-based prompt injection detection and secret redaction
- **Audit log:** question, source and trace stored in SQLite
- **Evaluation:** Ragas harness for faithfulness, answer relevancy, context precision and context recall
- **Packaging:** React UI served by FastAPI from a multi-stage Docker image

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[React + Vite UI]
    UI -->|/api/chats| API[FastAPI]
    UI -->|/api/ingest + admin key| API
    API --> G[Guardrails]
    G --> AG[LangGraph agent]
    API --> ING[Load and chunk]
    ING --> EMB[MiniLM embeddings]
    EMB --> PC[(Pinecone)]
    AG <--> PC
    AG <--> LLM[Groq LLM]
    AG <--> TV[Tavily search]
    API --> DB[(SQLite audit log)]
```

### Agent workflow

```mermaid
flowchart TD
    S([Question]) --> R{Route}
    R -->|casual chat| D[Direct reply]
    R -->|IT question| K[Retrieve top 4 chunks]
    K --> GK{Grade KB evidence}
    GK -->|good| AK[Answer from KB]
    GK -->|weak| W[Web search]
    W --> GW{Grade web evidence}
    GW -->|good| AW[Answer from web, flagged as external]
    GW -->|weak, retry left| RW[Rewrite query]
    RW --> K
    GW -->|weak, no retry left| I[Insufficient evidence]
```

## Tech stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph, LangChain |
| LLM | Groq |
| Embeddings | all-MiniLM-L6-v2 (384 dimensions, CPU) |
| Vector store | Pinecone serverless (cosine) |
| Web search | Tavily |
| Backend | FastAPI |
| Frontend | React, Vite |
| Evaluation | Ragas |
| Container | Docker |

## Getting started

### Configure

Create `.env` in the project root:

```env
GROQ_API_KEY=your_key
GROQ_MODEL=a_groq_model_with_json_mode
PINECONE_API_KEY=your_key
TAVILY_API_KEY=your_key
ADMIN_API_KEY=a_long_random_string
RAGAS_MODEL=a_groq_model_for_evaluation
```

Set `GROQ_MODEL` and `ADMIN_API_KEY` explicitly. The code defaults are not suitable for use.

> **Warning:** if the Pinecone index named in `PINECONE_INDEX_NAME` exists with a different vector dimension, the app deletes and recreates it.

### Run locally

```bash
pip install -r requirements.txt
python ingest_kb.py                 # index the sample policies
uvicorn app.main:app --reload       # backend on :8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

### Run with Docker

```bash
docker build -t ragent .
docker run -p 8000:8000 --env-file .env ragent
```

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/chats` | Body: `{"question": "..."}` |
| POST | `/api/ingest` | Multipart `file`, header `X-Admin-Key` |

## Testing and evaluation

```bash
pip install pytest
python -m pytest tests              # guardrail unit tests
python -m app.evaluation.evaluator  # Ragas evaluation
```

Latest run (27 Dec 2026). This is a small smoke test on the sample policies, not a benchmark: 5 questions, of which 4 took the knowledge base route and were scored.

| Metric | Score |
|---|---|
| Faithfulness | 0.90 |
| Answer relevancy | 0.88 |
| Context precision | 1.00 |
| Context recall | 1.00 |

## Current limitations

- No user authentication or rate limiting on the chat endpoint
- All documents share one Pinecone namespace
- Injection detection checks user input only, not retrieved documents or web results
- Unanswered company questions can be sent to external web search
- No upload size limit, and re-uploading a document creates duplicate chunks
- The SQLite audit log is lost when the container is replaced, unless stored on a persistent volume

## Roadmap

- [ ] Deploy to DigitalOcean
- [ ] User authentication (v2)
- [ ] Dataset isolation per user or organisation (v2)
- [ ] LangSmith tracing and monitoring
- [ ] Rate limiting, upload limits and error logging
- [ ] CI pipeline and workflow tests
- [ ] Larger evaluation set
