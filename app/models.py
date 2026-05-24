from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class IngestionResponse(BaseModel):
    status: str
    document_id: str
    parent_chunks_created: int
    child_chunks_created: int

class QueryRequest(BaseModel):
    query: str = Field(..., example="Why did Team A migrate from MongoDB to PostgreSQL?")
    team_filter: Optional[str] = None

class Contradiction(BaseModel):
    is_detected: bool
    details: str

class TimelineEvent(BaseModel):
    date: str
    event: str
    source: str

class SearchResultResponse(BaseModel):
    answer: str
    confidence_score: float
    detected_contradictions: Contradiction
    reconstructed_timeline: List[TimelineEvent]
    sources: List[Dict[str, Any]]
