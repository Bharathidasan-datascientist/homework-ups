"""RAG pipeline using LangChain and Groq LLM."""
import os
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from vector_store import load_vector_store, create_vector_store
from document_ingestion import ingest_documents
from hybrid_retriever import HybridRetriever
from reranker import CrossEncoderReranker
from confidence_scorer import ConfidenceScorer
from query_expander import QueryExpander


class RAGPipeline:
    """Retrieval-Augmented Generation pipeline for document Q&A."""

    def __init__(
        self,
        groq_api_key: str = None,
        vector_store_dir: str = "./chroma_db",
        enable_hybrid_search: bool = True,
        enable_reranking: bool = True,
        enable_query_expansion: bool = True,
        semantic_weight: float = 0.6,
    ):
        """Initialize the RAG pipeline.

        Args:
            groq_api_key: Groq API key (uses GROQ_API_KEY env var if not provided)
            vector_store_dir: Directory for vector store persistence
            enable_hybrid_search: Enable hybrid search (semantic + BM25)
            enable_reranking: Enable cross-encoder re-ranking
            enable_query_expansion: Enable query expansion
            semantic_weight: Weight for semantic search in hybrid search (0-1)
        """
        if groq_api_key is None:
            groq_api_key = os.getenv("GROQ_API_KEY")

        if not groq_api_key:
            raise ValueError("GROQ_API_KEY not found. Set it in .env or pass it as parameter.")

        self.llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0,
            groq_api_key=groq_api_key
        )

        self.vector_store_dir = vector_store_dir
        self.retriever = None
        self.qa_chain = None
        self.vector_store = None
        self.chunks = None

        # Initialize innovation components
        self.enable_hybrid_search = enable_hybrid_search
        self.enable_reranking = enable_reranking
        self.enable_query_expansion = enable_query_expansion
        self.semantic_weight = semantic_weight

        self.reranker = CrossEncoderReranker() if enable_reranking else None
        self.confidence_scorer = ConfidenceScorer()
        self.query_expander = QueryExpander(llm=self.llm, method="llm") if enable_query_expansion else None

    def ingest_and_build(self, document_dir: str = "./documents"):
        """Ingest documents and build the vector store."""
        print("Ingesting documents...")
        chunks = ingest_documents(document_dir)

        if not chunks:
            print("No documents to ingest.")
            return

        self.chunks = chunks  # Store for hybrid search
        print("Building vector store...")
        self.vector_store = create_vector_store(chunks, self.vector_store_dir)
        self._setup_retriever()

    def load_existing_store(self):
        """Load an existing vector store."""
        print("Loading vector store...")
        self.vector_store = load_vector_store(self.vector_store_dir)
        self._setup_retriever()

    def _setup_retriever(self):
        """Setup the retriever and QA chain."""
        # Setup base semantic retriever
        semantic_retriever = self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 4}
        )

        # Wrap with hybrid search if enabled
        if self.enable_hybrid_search and self.chunks:
            print("Using hybrid retriever (semantic + BM25)")
            self.retriever = HybridRetriever(
                semantic_retriever=semantic_retriever,
                chunks=self.chunks,
                semantic_weight=self.semantic_weight,
                k=4
            )
        else:
            print("Using semantic retriever only")
            self.retriever = semantic_retriever

        prompt_template = """Use the following pieces of context to answer the question at the end.
If you don't know the answer based on the context, just say that you don't know, don't try to make up an answer.

Context:
{context}

Question: {question}

Answer:"""

        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )

        # Modern LangChain LCEL chain
        self.qa_chain = (
            {"context": self.retriever, "question": RunnablePassthrough()}
            | PROMPT
            | self.llm
            | StrOutputParser()
        )

        print("RAG pipeline ready!")

    def query(self, question: str) -> dict:
        """Query the RAG pipeline with advanced retrieval features.

        Args:
            question: User query string

        Returns:
            Dict with answer, source_documents, confidence, and metrics
        """
        if self.qa_chain is None:
            raise ValueError("Pipeline not initialized. Call ingest_and_build() or load_existing_store() first.")

        # Step 1: Expand query if enabled
        queries_to_use = [question]
        if self.enable_query_expansion and self.query_expander:
            try:
                expanded = self.query_expander.expand(question)
                queries_to_use = expanded
            except Exception as e:
                print(f"Query expansion failed: {e}. Using original query.")
                queries_to_use = [question]

        # Step 2: Retrieve documents (potentially from multiple query variants)
        all_docs = []
        for query_variant in queries_to_use:
            try:
                docs = self.retriever.invoke(query_variant)
                all_docs.extend(docs)
            except Exception as e:
                print(f"Retrieval failed for query '{query_variant}': {e}")

        # Remove duplicates while preserving order
        seen = set()
        unique_docs = []
        for doc in all_docs:
            doc_content = doc.page_content if hasattr(doc, "page_content") else str(doc)
            if doc_content not in seen:
                seen.add(doc_content)
                unique_docs.append(doc)

        # Limit to top documents before re-ranking
        source_docs = unique_docs[:8] if unique_docs else []

        # Step 3: Re-rank documents if enabled and we have cross-encoder scores
        cross_encoder_scores = []
        if self.enable_reranking and self.reranker and source_docs:
            try:
                # Get re-ranked documents
                reranked = self.reranker.rerank(question, source_docs, top_k=4)
                source_docs = [doc for doc, _ in reranked]
                cross_encoder_scores = [score for _, score in reranked]
            except Exception as e:
                print(f"Re-ranking failed: {e}. Using original retrieval order.")
                cross_encoder_scores = [0.0] * len(source_docs)
        else:
            cross_encoder_scores = [0.0] * len(source_docs)

        # Step 4: Extract semantic scores if available (from hybrid retriever)
        semantic_scores = []
        try:
            # Try to get similarity scores from vector store directly
            from langchain_core.documents import Document
            if source_docs:
                # Get a base retriever and search with similarity_search_with_score
                if hasattr(self.vector_store, 'similarity_search_with_score'):
                    results_with_scores = self.vector_store.similarity_search_with_score(question, k=4)
                    semantic_scores = [score for _, score in results_with_scores]
                else:
                    semantic_scores = [0.0] * len(source_docs)
        except Exception as e:
            print(f"Could not extract semantic scores: {e}")
            semantic_scores = [0.0] * len(source_docs)

        # Step 5: Calculate confidence score
        confidence_result = self.confidence_scorer.score(
            question,
            source_docs,
            semantic_scores=semantic_scores,
            cross_encoder_scores=cross_encoder_scores
        )

        # Step 6: Generate answer using first query variant (original)
        answer = self.qa_chain.invoke(question)

        return {
            "answer": answer,
            "source_documents": source_docs[:4],  # Return top-4
            "confidence": confidence_result,
            "semantic_scores": semantic_scores[:4],
            "cross_encoder_scores": cross_encoder_scores[:4],
            "num_queries_used": len(queries_to_use),
            "metrics": {
                "documents_retrieved": len(unique_docs),
                "documents_after_reranking": len(source_docs),
                "query_variants": len(queries_to_use)
            }
        }

    def query_with_context(self, question: str) -> str:
        """Query and return answer with source context."""
        result = self.query(question)
        answer = result["answer"]

        if result["source_documents"]:
            answer += "\n\nSource documents:"
            for i, doc in enumerate(result["source_documents"], 1):
                answer += f"\n{i}. {doc.page_content[:200]}..."

        return answer
