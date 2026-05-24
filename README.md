# ShadowMind

Enterprise organizational memory and temporal reasoning engine. Upload team documents, search them with hybrid dense-sparse vector retrieval, and get synthesized answers with timelines, citations, and contradiction detection.

## Features

- **Document ingestion** — Upload `.txt`, `.md`, or `.log` files with team and source metadata
- **Hierarchical chunking** — Parent/child segmentation for long documents
- **Hybrid search** — Dense + sparse vectors merged with Reciprocal Rank Fusion (RRF)
- **Temporal reasoning** — Reconstructs chronological timelines from retrieved chunks
- **Contradiction detection** — Flags conflicting facts across source documents
- **Web UI** — Single-page dashboard served by the FastAPI backend

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, Uvicorn |
| Vector DB | Qdrant (with in-memory fallback) |
| Embeddings | FastEmbed via `qdrant-client` (BGE dense + SPLADE sparse) |
| Frontend | HTML, CSS, vanilla JavaScript |

## Project structure

```
ShadowMind/
├── app/
│   ├── main.py              # API routes and frontend serving
│   ├── config.py            # Settings from environment
│   ├── models.py            # Pydantic request/response schemas
│   └── services/
│       ├── ingestion.py     # Hierarchical document chunking
│       ├── vector_db.py     # Qdrant hybrid search
│       └── reasoning.py     # Timeline and contradiction logic
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── requirements.txt
├── .env.example             # Environment template (safe to commit)
└── .env                     # Local configuration (gitignored)
```

## Prerequisites

- Python 3.10+
- (Optional) [Docker Desktop](https://www.docker.com/products/docker-desktop/) for persistent Qdrant storage

## Setup

1. **Clone and enter the project**

   ```powershell
   cd ShadowMind
   ```

2. **Create and activate a virtual environment**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**

   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment**

   Copy the example file and edit if needed:

   ```powershell
   copy .env.example .env
   ```

   `.env` is gitignored. Use `.env.example` as the template for required variables.

## Running the app

```powershell
python -m app.main
```

Open **http://127.0.0.1:8000** in your browser.

On first query or ingest, embedding models are downloaded automatically (may take a minute).

### Port already in use

If you see `Port 8000 is already in use`, stop the other process or change `APP_PORT` in `.env`:

```powershell
netstat -ano | findstr ":8000"
Stop-Process -Id <PID> -Force
```

## Qdrant (optional, persistent storage)

Without Qdrant, the app runs in **in-memory mode**. Data is cleared when the server stops.

For persistent storage:

1. Start Docker Desktop
2. Run Qdrant:

   ```powershell
   docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
   ```

3. Restart ShadowMind — the status badge should show **Qdrant Connected**

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Server and Qdrant status |
| `POST` | `/api/ingest` | Upload and index a document |
| `POST` | `/api/query` | Search organizational memory |

### Ingest

`multipart/form-data` with fields:

- `file` — document file
- `team` — owning team name
- `source` — document source label

### Query

```json
{
  "query": "Why did Team A migrate from MongoDB to PostgreSQL?",
  "team_filter": "Team A"
}
```

`team_filter` is optional.

## How it works

1. **Ingest** — Documents are split into parent/child chunks, embedded (dense + sparse), and stored in Qdrant.
2. **Query** — Hybrid search retrieves the top matching chunks using RRF.
3. **Reason** — The engine builds a timeline, checks for contradictions, and synthesizes an answer with citations.

## License

MIT (or your chosen license)
# ShadowMind
