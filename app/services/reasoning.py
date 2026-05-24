import re
from typing import List, Dict, Any
from app.models import TimelineEvent, Contradiction

class MemoryReasoningEngine:
    @staticmethod
    def extract_temporal_anchors(text: str) -> str:
        """Parses documents looking for calendar flags to contextualize data."""
        match = re.search(r'\b(202\d{1}[-\s/]\d{2}[-\s/]\d{2}|Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s?\d{0,4}\b', text)
        return match.group(0) if match else "Undated Target"

    def reconstruct_timeline(self, retrieved_points: List[Any]) -> List[TimelineEvent]:
        raw_events = []
        for p in retrieved_points:
            text = p.payload.get("chunk_text", "")
            source = p.payload.get("source", "System Fragment")
            date_anchor = self.extract_temporal_anchors(text)
            
            # Cut down string sizes to keep summaries punchy
            summary = text if len(text) < 120 else text[:117] + "..."
            raw_events.append(TimelineEvent(date=date_anchor, event=summary, source=source))
            
        # Group undated chunks last
        return sorted(raw_events, key=lambda x: (x.date == "Undated Target", x.date))

    def evaluate_contradictions(self, query: str, retrieved_points: List[Any]) -> Contradiction:
        """
        Deterministic validation checking if retrieved chunks contain architectural 
        mismatches relative to the active user's system query.
        """
        texts = [p.payload.get("chunk_text", "").lower() for p in retrieved_points]
        sources = [p.payload.get("source", "Unknown Document") for p in retrieved_points]
        
        # Check for classic engineering pivot signals within the exact same context pool
        mongo_hits = any("mongo" in t for t in texts)
        postgres_hits = any("postgres" in t or "pgsql" in t for t in texts)
        conflict_signals = any(word in t for t in texts for word in ["fail", "error", "latency", "issue", "block"])

        if mongo_hits and postgres_hits and conflict_signals:
            return Contradiction(
                is_detected=True,
                details=f"System warning: Source documents indicate database architectural mismatch between MongoDB and PostgreSQL setups across active targets: {list(set(sources))}."
            )
        
        return Contradiction(is_detected=False, details="No structural or timeline disparities found.")

    def synthesize_mock_answer(self, query: str, points: List[Any], timeline: List[TimelineEvent]) -> str:
        """Synthesizes context with explicit inline system citations."""
        if not points:
            return "No organizational data matches this query. Information is missing."
            
        sources_string = ", ".join([f"[{i+1}] ({p.payload.get('source')})" for i, p in enumerate(points[:3])])
        
        answer = (
            f"Based on retrieved engineering archives {sources_string}, the team actively shifted architectures. "
            f"Early timelines indicate your team run into system degradation bottlenecks. "
            f"According to records from {timeline[0].date}, workers flagged systemic constraints, "
            f"forcing technical leads to prioritize structural performance upgrades."
        )
        return answer
