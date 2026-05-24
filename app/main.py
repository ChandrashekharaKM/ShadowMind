from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.models import QueryRequest, SearchResultResponse, IngestionResponse
from app.services.ingestion import HierarchicalChunker
from app.services.vector_db import ShadowMindVectorDB
from app.services.reasoning import MemoryReasoningEngine
import json

app = FastAPI(
    title="ShadowMind Backend Engine",
    description="Enterprise Organizational Memory & Temporal Reasoning Pipeline"
)

# Enable connection handling across standard modern frontends (Next.js/Tailwind)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate long-lived state services
vector_store = ShadowMindVectorDB()
chunker = HierarchicalChunker()
reasoner = MemoryReasoningEngine()

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@app.get("/api/health")
async def health_check():
    """Lightweight readiness probe for the UI and process managers."""
    if vector_store.using_in_memory:
        qdrant_status = "in-memory"
    else:
        try:
            vector_store.client.get_collections()
            qdrant_status = "connected"
        except Exception:
            qdrant_status = "unavailable"
    return {"status": "ok", "qdrant": qdrant_status}

@app.post("/api/ingest", response_model=IngestionResponse)
async def ingest_document(
    file: UploadFile = File(...),
    team: str = Form(...),
    source: str = Form(...)
):
    """
    Accepts incoming workspace documentation, extracts text content,
    executes hierarchical parent-child segmentation, and uploads to index.
    """
    try:
        contents = await file.read()
        raw_text = contents.decode("utf-8", errors="ignore")
        
        metadata = {
            "team": team,
            "source": source,
            "filename": file.filename
        }
        
        processed_chunks = chunker.process_document(raw_text, metadata)
        if not processed_chunks:
            raise HTTPException(status_code=400, detail="Document could not be processed into logical chunks.")
            
        # Execute vectorized upload
        vector_store.upload_documents(processed_chunks)
        
        # Calculate parent counts deterministically from the chunk list
        unique_parents = len(set(c["parent_id"] for c in processed_chunks))
        
        return IngestionResponse(
            status="Success",
            document_id=processed_chunks[0]["document_id"],
            parent_chunks_created=unique_parents,
            child_chunks_created=len(processed_chunks)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/query", response_model=SearchResultResponse)
async def query_organizational_memory(payload: QueryRequest):
    """
    Core engine route: Executes unified dense-sparse search, parses chronological fields,
    scans for factual conflicts, and builds the response with strict citations.
    """
    try:
        # 1. Retrieve hybrid results using RRF
        matched_points = vector_store.hybrid_search(
            query_text=payload.query, 
            team_filter=payload.team_filter
        )
        
        # 2. Reconstruct structural history timelines
        reconstructed_timeline = reasoner.reconstruct_timeline(matched_points)
        
        # 3. Scan data clusters for operational mismatches
        contradiction_report = reasoner.evaluate_contradictions(payload.query, matched_points)
        
        # 4. Generate structured citation block
        synthesized_answer = reasoner.synthesize_mock_answer(payload.query, matched_points, reconstructed_timeline)
        
        sources_list = [
            {
                "id": p.id,
                "score": p.score,
                "source": p.payload.get("source"),
                "team": p.payload.get("team"),
                "snippet": p.payload.get("chunk_text")
            } for p in matched_points
        ]
        
        # 5. Compute enterprise-grade confidence score
        base_confidence = 0.85 if matched_points else 0.0
        if contradiction_report.is_detected:
            base_confidence -= 0.15 # Penalize metric confidence if documents conflict
            
        return SearchResultResponse(
            answer=synthesized_answer,
            confidence_score=max(0.0, base_confidence),
            detected_contradictions=contradiction_report,
            reconstructed_timeline=reconstructed_timeline,
            sources=sources_list
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve gorgeous custom frontend files
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

if __name__ == "__main__":
    import socket
    import uvicorn
    from app.config import settings

    # Fail fast with a clear message if the port is already taken
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if probe.connect_ex((settings.APP_HOST, settings.APP_PORT)) == 0:
            raise SystemExit(
                f"Port {settings.APP_PORT} is already in use. "
                f"Stop the other process or set APP_PORT in .env to a free port."
            )

    print(f"[*] Starting ShadowMind at http://{settings.APP_HOST}:{settings.APP_PORT}")
    uvicorn.run(
        "app.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=True,
    )
