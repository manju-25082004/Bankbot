"""
RAG (Retrieval-Augmented Generation) Service
- Multilingual sentence-transformers embeddings
- FAISS vector database
- Bilingual (Tamil + English) banking knowledge base
"""

import json
import os
import pickle
import numpy as np
from typing import List, Tuple, Optional
from pathlib import Path

from app.core.config import settings


class RAGService:
    def __init__(self):
        self.embedder = None
        self.index = None
        self.knowledge_base = []
        self.is_ready = False

    async def initialize(self):
        """Load models and build/load FAISS index."""
        try:
            print("📚 Initializing RAG service...")
            self._load_knowledge_base()
            self._load_embedder()
            self._build_or_load_index()
            self.is_ready = True
            print(f"✅ RAG ready — {len(self.knowledge_base)} knowledge entries indexed.")
        except Exception as e:
            print(f"❌ RAG initialization failed: {e}")
            self.is_ready = False

    def _load_knowledge_base(self):
        """Load bilingual banking knowledge from JSON."""
        kb_path = Path(settings.KNOWLEDGE_BASE_PATH)
        if not kb_path.exists():
            raise FileNotFoundError(f"Knowledge base not found: {kb_path}")
        with open(kb_path, "r", encoding="utf-8") as f:
            self.knowledge_base = json.load(f)
        print(f"  📖 Loaded {len(self.knowledge_base)} knowledge entries.")

    def _load_embedder(self):
        """Load multilingual sentence-transformers model."""
        from sentence_transformers import SentenceTransformer
        print(f"  🤖 Loading embedding model: {settings.EMBEDDING_MODEL}")
        self.embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
        print("  ✅ Embedding model loaded.")

    def _build_or_load_index(self):
        """Build FAISS index from knowledge base or load cached."""
        import faiss

        index_path = Path(settings.FAISS_INDEX_PATH)
        pkl_path = index_path.with_suffix(".pkl")

        if index_path.exists() and pkl_path.exists():
            print("  📦 Loading cached FAISS index...")
            self.index = faiss.read_index(str(index_path))
            with open(pkl_path, "rb") as f:
                self.knowledge_base = pickle.load(f)
            print(f"  ✅ FAISS index loaded ({self.index.ntotal} vectors).")
        else:
            print("  🔨 Building FAISS index from knowledge base...")
            self._build_index(faiss, index_path, pkl_path)

    def _build_index(self, faiss, index_path: Path, pkl_path: Path):
        """Build and persist FAISS index."""
        # Create searchable text combining question + answer for richer embedding
        texts = []
        for item in self.knowledge_base:
            text = (
    f"Category: {item.get('category','banking')}\n"
    f"Language: {item.get('language','en')}\n"
    f"Question: {item['question']}\n"
    f"Answer: {item['answer']}"
)
       
            texts.append(text)

        print(f"  🔢 Encoding {len(texts)} entries...")
        embeddings = self.embedder.encode(texts, show_progress_bar=True, normalize_embeddings=True)
        embeddings = np.array(embeddings, dtype="float32")

        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)  # Inner Product = cosine sim (with normalized vectors)
        self.index.add(embeddings)

        # Persist
        index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(index_path))
        with open(pkl_path, "wb") as f:
            pickle.dump(self.knowledge_base, f)
        print(f"  ✅ FAISS index built and saved ({self.index.ntotal} vectors, dim={dim}).")

    def retrieve(self, query: str, top_k: int = None) -> List[dict]:
        """Retrieve top-k relevant knowledge entries for a query."""
        if not self.is_ready or self.index is None:
            return []

        k = top_k or settings.TOP_K_RESULTS
        query_embedding = self.embedder.encode(
    [query],
    normalize_embeddings=True,
    convert_to_numpy=True
)
        query_embedding = np.array(query_embedding, dtype="float32")

        scores, indices = self.index.search(query_embedding, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.knowledge_base) and score > 0.3:  # Relevance threshold
                entry = self.knowledge_base[idx].copy()
                entry["score"] = float(score)
                results.append(entry)
        results.sort(key=lambda x: x["score"], reverse=True)
        return results

    def detect_language(self, text: str) -> str:
        """
        Simple language detection based on Tamil Unicode range.
        Tamil characters: U+0B80–U+0BFF
        Falls back to langdetect for ambiguous cases.
        """
        tamil_chars = sum(1 for c in text if '\u0B80' <= c <= '\u0BFF')
        total_alpha = sum(1 for c in text if c.isalpha())

        if total_alpha == 0:
            return "en-IN"

        tamil_ratio = tamil_chars / total_alpha
        if tamil_ratio > 0.3:
            return "ta-IN"

        # Try langdetect for Roman-script Tamil (Tanglish)
        try:
            from langdetect import detect
            detected = detect(text)
            if detected == "ta":
                return "ta-IN"
        except Exception:
            pass

        return "en-IN"

    def generate_response(self, query: str, context_entries: List[dict], language: str) -> Tuple[str, List[str]]:
        """
        Generate a response using retrieved context.
        Uses HuggingFace flan-t5 or falls back to template-based response.
        """

        # 🔥 FORM ASSISTANT CHECK
        #form_response = self._handle_form_logic(query, language)
        #if form_response:
        #    return form_response, ["form_assistant"]
        sources = [entry.get("category", "banking") for entry in context_entries]

        if not context_entries:
            if language == "ta-IN":
                return (
                    "மன்னிக்கவும், உங்கள் கேள்விக்கான தகவல் என்னிடம் இல்லை. "
                    "தயவுசெய்து எங்கள் வாடிக்கையாளர் சேவை மையத்தை 1800-425-3800 என்ற எண்ணில் தொடர்பு கொள்ளுங்கள்.",
                    []
                )
            return (
                "I'm sorry, I don't have specific information about that. "
                "Please contact our customer service at 1800-425-3800 for detailed assistance.",
                []
            )

        # Build context from retrieved entries
        context_parts = []
        for entry in context_entries[:3]:
            context_parts.append(f"Q: {entry['question']}\nA: {entry['answer']}")
        context = "\n\n".join(context_parts)

        # Try LLM generation
        response = self._try_llm_generation(query, context, language)
        if response:
            return response, list(set(sources))

        # Fallback: return best matching answer
        best = context_entries[0]
        answer = best["answer"]

        if language == "ta-IN" and best.get("language") != "ta":
            # Prepend Tamil note
            answer = answer

        return answer, list(set(sources))

    def _try_llm_generation(self, query: str, context: str, language: str) -> Optional[str]:
        """Attempt LLM-based response generation using flan-t5."""
        try:
            from transformers import pipeline

            lang_hint = "Tamil" if language == "ta-IN" else "English"
            prompt = (
    f"You are a strict banking assistant.\n"
    f"ONLY answer using the information provided in the context.\n"
    f"Do NOT add extra information.\n"
    f"If the answer is not clearly available in the context, say you don't know.\n"
    f"Answer in {lang_hint} only.\n\n"
    f"Context:\n{context}\n\n"
    f"Customer Question: {query}\n\n"
    f"Answer:"
)

            # Lazy-load pipeline (cached after first call)
            if not hasattr(self, "_llm_pipeline"):
                print("  🤗 Loading flan-t5 pipeline (first time only)...")
                self._llm_pipeline = pipeline(
                    "text2text-generation",
                    model=settings.HF_MODEL,
                    max_new_tokens=256,
                    do_sample=False,
                )

            result = self._llm_pipeline(prompt, max_new_tokens=256)
            generated = result[0]["generated_text"].strip()

            if generated and len(generated) > 20:
                return generated

        except Exception as e:
            print(f"  ⚠️  LLM generation skipped: {e}")

        return None

    def _handle_form_logic(self, query: str, language: str):
        import json
        from pathlib import Path

        forms_path = Path("app/data/forms_master.json")
        if not forms_path.exists():
            return None

        with open(forms_path, "r", encoding="utf-8") as f:
            forms = json.load(f)

        query_lower = query.lower()

        # 1️⃣ Check full form guide request
        for form_key, form_data in forms.items():
            for keyword in form_data.get("keywords", []):
                if keyword.lower() in query_lower:
                    guide = form_data["guide_ta"] if language == "ta-IN" else form_data["guide_en"]
                    return "\n".join(guide)

        # 2️⃣ Check field explanation request
        for form_key, form_data in forms.items():
            for field_name, field_data in form_data.get("fields", {}).items():
                if field_name.lower() in query_lower:
                    return field_data["explain_ta"] if language == "ta-IN" else field_data["explain_en"]

        return None
# Singleton instance
rag_service = RAGService()
