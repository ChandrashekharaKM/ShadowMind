import uuid
import re
from typing import List, Dict, Any
import tiktoken

class HierarchicalChunker:
    def __init__(self):
        # Fallback tokenizer to keep approximate token limits uniform
        self.tokenizer = tiktoken.get_encoding("cl100k_base")

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))

    def clean_text(self, text: str) -> str:
        # Standardize workspace whitespaces and newlines
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def process_document(self, raw_text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parses raw text looking for logical headers or structural shifts,
        producing explicit Parent-Child structural pairs.
        """
        doc_id = str(uuid.uuid4())
        
        # Split text by typical Markdown or documentation section structures
        sections = re.split(r'(===\s*|\s*##+\s+)', raw_text)
        
        chunks_to_upsert = []
        current_section = ""
        
        for part in sections:
            if not part.strip():
                continue
            
            current_section += part
            token_count = self.count_tokens(current_section)
            
            # Parent chunk threshold reached (~1000 tokens)
            if token_count >= 800 or part == sections[-1]:
                parent_id = str(uuid.uuid4())
                parent_text = self.clean_text(current_section)
                
                # Create Child sliding segments inside the parent body (~200 tokens each)
                words = parent_text.split()
                child_size = 40
                child_stride = 20
                
                for i in range(0, len(words), child_stride):
                    child_words = words[i:i + child_size]
                    if not child_words:
                        break
                        
                    child_text = " ".join(child_words)
                    
                    child_meta = metadata.copy()
                    child_meta.update({
                        "document_id": doc_id,
                        "parent_id": parent_id,
                        "parent_text": parent_text,
                        "chunk_type": "child",
                        "text": child_text
                    })
                    
                    chunks_to_upsert.append(child_meta)
                    if i + child_size >= len(words):
                        break
                
                current_section = "" # Clear buffer for next parent structural block
                
        return chunks_to_upsert
