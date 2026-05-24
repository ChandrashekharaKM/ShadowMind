import uuid
from qdrant_client import QdrantClient, models
from app.config import settings
from typing import List, Dict, Any

_qdrant_fallback_logged = False

class ShadowMindVectorDB:
    def __init__(self):
        global _qdrant_fallback_logged
        self.using_in_memory = False

        try:
            if settings.QDRANT_HOST == ":memory:":
                self.client = QdrantClient(":memory:")
                self.using_in_memory = True
            else:
                self.client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT, timeout=3.0)
                self.client.get_collections()
        except Exception:
            if not _qdrant_fallback_logged:
                print(
                    f"[*] Qdrant not reachable at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}. "
                    "Using in-memory storage (data clears when the server stops). "
                    "Start Qdrant with Docker Desktop running: "
                    "docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant"
                )
                _qdrant_fallback_logged = True
            self.client = QdrantClient(":memory:")
            self.using_in_memory = True
        self._ensure_collection()

    def _ensure_collection(self):
        """Creates or updates a native hybrid collection with explicit models."""
        if not self.client.collection_exists(settings.COLLECTION_NAME):
            self.client.create_collection(
                collection_name=settings.COLLECTION_NAME,
                vectors_config={
                    "dense": models.VectorParams(
                        size=self.client.get_embedding_size(settings.DENSE_MODEL_NAME),
                        distance=models.Distance.COSINE
                    )
                },
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams()
                }
            )

    def upload_documents(self, processed_chunks: List[Dict[str, Any]]):
        """Asynchronously converts raw chunks into Dense/Sparse fields and upserts."""
        documents = []
        payloads = []
        ids = []

        for chunk in processed_chunks:
            text_content = chunk["text"]
            point_id = str(uuid.uuid4())
            
            # Map structural data directly onto fastembed targets
            documents.append({
                "dense": models.Document(text=text_content, model=settings.DENSE_MODEL_NAME),
                "sparse": models.Document(text=text_content, model=settings.SPARSE_MODEL_NAME)
            })
            payloads.append({
                "chunk_text": text_content,
                **chunk
            })
            ids.append(point_id)

        self.client.upload_collection(
            collection_name=settings.COLLECTION_NAME,
            vectors=documents,
            payload=payloads,
            ids=ids
        )

    def hybrid_search(self, query_text: str, team_filter: str = None) -> List[Any]:
        """Runs synchronized dense and sparse vector lookups, using native RRF."""
        filter_conditions = []
        if team_filter:
            filter_conditions.append(
                models.FieldCondition(
                    key="team",
                    match=models.MatchValue(value=team_filter)
                )
            )

        query_filter = models.Filter(must=filter_conditions) if filter_conditions else None

        # Execute single stage multi-query prefetch with Reciprocal Rank Fusion
        response = self.client.query_points(
            collection_name=settings.COLLECTION_NAME,
            prefetch=[
                models.Prefetch(
                    query=models.Document(text=query_text, model=settings.DENSE_MODEL_NAME),
                    using="dense",
                    filter=query_filter,
                    limit=20
                ),
                models.Prefetch(
                    query=models.Document(text=query_text, model=settings.SPARSE_MODEL_NAME),
                    using="sparse",
                    filter=query_filter,
                    limit=20
                )
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=7
        )
        return response.points
