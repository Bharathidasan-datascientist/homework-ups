"""Document re-ranker using cross-encoder models for improved relevance scoring."""
from typing import List, Tuple
from langchain_core.documents import Document


class CrossEncoderReranker:
    """Re-ranks documents using a cross-encoder model for improved relevance."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        """Initialize the re-ranker with a cross-encoder model.

        Args:
            model_name: HuggingFace cross-encoder model name
        """
        self.model_name = model_name
        self.model = None
        self._load_model()

    def _load_model(self):
        """Load the cross-encoder model."""
        try:
            from sentence_transformers import CrossEncoder

            self.model = CrossEncoder(self.model_name)
            print(f"Cross-encoder model loaded: {self.model_name}")
        except ImportError:
            print("Warning: sentence-transformers not found. Install with: pip install sentence-transformers")
            self.model = None
        except Exception as e:
            print(f"Warning: Failed to load cross-encoder model: {e}")
            self.model = None

    def rerank(self, query: str, documents: List[Document], top_k: int = 4) -> List[Tuple[Document, float]]:
        """Re-rank documents based on relevance to the query.

        Args:
            query: User query string
            documents: List of documents to re-rank
            top_k: Number of top documents to return

        Returns:
            List of (document, score) tuples, sorted by relevance score (descending)
        """
        if self.model is None:
            print("Cross-encoder model not available. Returning documents as-is.")
            return [(doc, 0.0) for doc in documents[:top_k]]

        if not documents:
            return []

        try:
            # Prepare pairs for cross-encoder: [(query, doc.page_content), ...]
            pairs = [
                [query, doc.page_content if hasattr(doc, "page_content") else str(doc)]
                for doc in documents
            ]

            # Get cross-encoder scores
            scores = self.model.predict(pairs)

            # Pair documents with scores
            doc_score_pairs = list(zip(documents, scores))

            # Sort by score (descending)
            doc_score_pairs.sort(key=lambda x: x[1], reverse=True)

            # Return top-k
            return doc_score_pairs[:top_k]

        except Exception as e:
            print(f"Re-ranking failed: {e}. Returning documents as-is.")
            return [(doc, 0.0) for doc in documents[:top_k]]

    def rerank_with_documents(
        self, query: str, documents: List[Document], top_k: int = 4
    ) -> List[Document]:
        """Re-rank documents and return only the Document objects.

        Args:
            query: User query string
            documents: List of documents to re-rank
            top_k: Number of top documents to return

        Returns:
            List of re-ranked documents
        """
        reranked = self.rerank(query, documents, top_k)
        return [doc for doc, _ in reranked]

    def get_scores(self, query: str, documents: List[Document]) -> List[float]:
        """Get cross-encoder scores for documents without re-ranking.

        Args:
            query: User query string
            documents: List of documents to score

        Returns:
            List of scores corresponding to each document
        """
        if self.model is None:
            return [0.0] * len(documents)

        try:
            pairs = [
                [query, doc.page_content if hasattr(doc, "page_content") else str(doc)]
                for doc in documents
            ]
            scores = self.model.predict(pairs)
            return scores.tolist()

        except Exception as e:
            print(f"Scoring failed: {e}. Returning zero scores.")
            return [0.0] * len(documents)
