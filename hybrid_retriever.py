"""Hybrid retriever combining semantic search with BM25 keyword search."""
from typing import List
from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document
from langchain_core.callbacks import CallbackManagerForRetrieverRun


class HybridRetriever:
    """Combines semantic similarity and BM25 keyword search using Reciprocal Rank Fusion."""

    def __init__(
        self,
        semantic_retriever,
        chunks: List[str],
        semantic_weight: float = 0.6,
        k: int = 4
    ):
        """Initialize hybrid retriever.

        Args:
            semantic_retriever: LangChain retriever for semantic search
            chunks: List of text chunks for BM25
            semantic_weight: Weight for semantic results (0-1), remainder goes to BM25
            k: Number of results to return
        """
        self.semantic_retriever = semantic_retriever
        self.chunks = chunks
        self.semantic_weight = semantic_weight
        self.k = k

        # Initialize BM25 retriever
        try:
            self.bm25_retriever = BM25Retriever.from_texts(chunks)
            self.bm25_retriever.k = k * 2  # Retrieve more for merging
            self.has_bm25 = True
        except Exception as e:
            print(f"Warning: BM25 initialization failed: {e}. Using semantic search only.")
            self.has_bm25 = False

    def get_relevant_documents(self, query: str) -> List[Document]:
        """Get relevant documents using hybrid search.

        Args:
            query: User query string

        Returns:
            List of relevant documents
        """
        try:
            # Get semantic results
            semantic_docs = self.semantic_retriever.invoke(query)

            # If BM25 is not available, return semantic results only
            if not self.has_bm25:
                return semantic_docs

            # Get BM25 results
            try:
                bm25_docs = self.bm25_retriever.invoke(query)
            except Exception as e:
                print(f"BM25 retrieval failed: {e}. Using semantic results only.")
                return semantic_docs

            # Merge results using Reciprocal Rank Fusion (RRF)
            merged = self._reciprocal_rank_fusion(
                semantic_docs, bm25_docs, self.semantic_weight
            )

            # Return top-k
            return merged[: self.k]

        except Exception as e:
            print(f"Hybrid retrieval failed: {e}. Returning empty results.")
            return []

    def _reciprocal_rank_fusion(
        self, semantic_docs: List[Document], bm25_docs: List[Document], semantic_weight: float
    ) -> List[Document]:
        """Merge results using Reciprocal Rank Fusion.

        RRF formula: score = sum(1 / (k + rank)) for each ranker
        Then blend with weights.

        Args:
            semantic_docs: Results from semantic search
            bm25_docs: Results from BM25 search
            semantic_weight: Weight for semantic results (e.g., 0.6 for 60% semantic, 40% BM25)

        Returns:
            Merged and sorted document list
        """
        # Create doc_id → document mapping
        doc_map = {}

        # Assign semantic scores
        semantic_scores = {}
        for rank, doc in enumerate(semantic_docs):
            doc_id = id(doc)  # Use object id as unique identifier
            semantic_scores[doc_id] = 1.0 / (60 + rank + 1)
            doc_map[doc_id] = doc

        # Assign BM25 scores
        bm25_scores = {}
        bm25_weight = 1.0 - semantic_weight
        for rank, doc in enumerate(bm25_docs):
            # Create a new doc for BM25 to match by content
            doc_id = doc.page_content if hasattr(doc, "page_content") else str(doc)
            if doc_id not in bm25_scores:
                bm25_scores[doc_id] = 0
            bm25_scores[doc_id] += 1.0 / (60 + rank + 1)
            if doc_id not in doc_map:
                doc_map[doc_id] = doc

        # Combine scores
        combined_scores = {}
        for doc_id in doc_map:
            sem_score = semantic_scores.get(doc_id, 0) * semantic_weight
            bm25_score = bm25_scores.get(doc_id, 0) * bm25_weight
            combined_scores[doc_id] = sem_score + bm25_score

        # Sort by combined score (descending)
        sorted_docs = sorted(
            combined_scores.items(), key=lambda x: x[1], reverse=True
        )

        # Return documents in order
        return [doc_map[doc_id] for doc_id, _ in sorted_docs]

    async def aget_relevant_documents(self, query: str) -> List[Document]:
        """Async version of get_relevant_documents."""
        return self.get_relevant_documents(query)
