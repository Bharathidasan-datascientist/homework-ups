"""Streamlit web interface for the RAG document Q&A system."""
import os
import sys
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import streamlit as st
from rag_pipeline import RAGPipeline


def load_env():
    """Load environment variables from .env file."""
    load_dotenv()


def _log_feedback(question: str, rating: str):
    """Log user feedback for analysis and improvement.

    Args:
        question: The user's question
        rating: Feedback rating ('helpful', 'not_helpful', 'excellent')
    """
    feedback_file = Path("feedback_log.jsonl")

    feedback_entry = {
        "timestamp": datetime.now().isoformat(),
        "question": question,
        "rating": rating
    }

    try:
        with open(feedback_file, "a") as f:
            f.write(json.dumps(feedback_entry) + "\n")
        st.session_state.feedback_logged = True
    except Exception as e:
        st.warning(f"Could not log feedback: {e}")


def initialize_pipeline(
    enable_hybrid: bool = True,
    enable_reranking: bool = True,
    enable_query_expansion: bool = True,
    semantic_weight: float = 0.6
) -> RAGPipeline:
    """Initialize and setup the RAG pipeline.

    Args:
        enable_hybrid: Enable hybrid search
        enable_reranking: Enable cross-encoder re-ranking
        enable_query_expansion: Enable query expansion
        semantic_weight: Weight for semantic search in hybrid mode

    Returns:
        Initialized RAGPipeline instance
    """
    load_env()

    vector_store_dir = "./chroma_db"
    pipeline = RAGPipeline(
        vector_store_dir=vector_store_dir,
        enable_hybrid_search=enable_hybrid,
        enable_reranking=enable_reranking,
        enable_query_expansion=enable_query_expansion,
        semantic_weight=semantic_weight
    )

    if Path(vector_store_dir).exists():
        pipeline.load_existing_store()
    else:
        pipeline.ingest_and_build()

    return pipeline


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Document Q&A System",
        page_icon="📚",
        layout="wide"
    )

    st.title("📚 Document Q&A System")
    st.markdown("Ask questions about your documents using AI-powered search and retrieval.")

    # Initialize session state
    if "pipeline" not in st.session_state:
        with st.spinner("Initializing RAG pipeline..."):
            try:
                st.session_state.pipeline = initialize_pipeline()
                st.session_state.initialized = True
            except Exception as e:
                st.error(f"Error initializing pipeline: {e}")
                st.session_state.initialized = False
                return

    if not st.session_state.initialized:
        st.error("Pipeline not initialized. Please check your configuration.")
        return

    # Sidebar configuration
    with st.sidebar:
        st.header("Configuration")
        st.markdown("### Retrieval Settings")

        # Retrieval count
        num_results = st.slider(
            "Number of source documents to retrieve",
            min_value=1,
            max_value=10,
            value=4
        )

        st.markdown("### Advanced Features")

        # Hybrid search toggle
        enable_hybrid = st.checkbox(
            "🔀 Enable Hybrid Search",
            value=True,
            help="Combine semantic + keyword search for better coverage"
        )

        # Re-ranking toggle
        enable_reranking = st.checkbox(
            "📊 Enable Re-ranking",
            value=True,
            help="Use cross-encoder to improve result relevance"
        )

        # Query expansion toggle
        enable_query_expansion = st.checkbox(
            "🔍 Enable Query Expansion",
            value=True,
            help="Auto-generate alternative query phrasings"
        )

        # Show confidence toggle
        show_confidence = st.checkbox(
            "📈 Show Confidence Score",
            value=True,
            help="Display answer confidence indicator"
        )

        # Semantic weight slider (only if hybrid enabled)
        if enable_hybrid:
            semantic_weight = st.slider(
                "Semantic vs Keyword Balance",
                min_value=0.0,
                max_value=1.0,
                value=0.6,
                step=0.1,
                help="0.0 = keyword only, 1.0 = semantic only"
            )
        else:
            semantic_weight = 1.0

        st.markdown("### About")
        st.info(
            "This system uses:\n"
            "- **LangChain** for orchestration\n"
            "- **Groq LLM** for fast inference\n"
            "- **HuggingFace embeddings** (all-MiniLM-L6-v2)\n"
            "- **ChromaDB** for vector storage\n"
            "- **Advanced retrieval**: Hybrid search, re-ranking, query expansion"
        )

    # Main interface
    st.markdown("---")

    # Question input
    question = st.text_area(
        "Enter your question:",
        placeholder="What is the company's revenue growth?",
        height=100
    )

    col1, col2 = st.columns([1, 4])

    with col1:
        submit_button = st.button("🔍 Search", use_container_width=True)

    if submit_button and question.strip():
        with st.spinner("Searching documents and generating answer..."):
            try:
                # Update pipeline settings based on sidebar
                pipeline = st.session_state.pipeline
                pipeline.enable_hybrid_search = enable_hybrid
                pipeline.enable_reranking = enable_reranking
                pipeline.enable_query_expansion = enable_query_expansion
                pipeline.semantic_weight = semantic_weight

                # Update retriever with selected number of results
                pipeline.retriever = pipeline.vector_store.as_retriever(
                    search_type="similarity",
                    search_kwargs={"k": num_results}
                )

                result = pipeline.query(question)

                # Store result in session state for feedback
                st.session_state.last_question = question
                st.session_state.last_result = result

                # Display confidence score if enabled
                if show_confidence and "confidence" in result:
                    confidence = result["confidence"]
                    overall_score = confidence.get("overall", 0)
                    scorer = pipeline.confidence_scorer

                    emoji = scorer.get_confidence_emoji(overall_score)
                    label = scorer.get_confidence_label(overall_score)

                    st.markdown(f"### {emoji} Confidence: {overall_score:.0f}% ({label})")

                    if overall_score < 50:
                        st.warning("Low confidence answer - verify with source documents below.")

                    # Show detailed metrics in expander
                    with st.expander("View Retrieval Metrics"):
                        metrics = result.get("metrics", {})
                        st.markdown(f"- **Documents Retrieved**: {metrics.get('documents_retrieved', 'N/A')}")
                        st.markdown(f"- **After Re-ranking**: {metrics.get('documents_after_reranking', 'N/A')}")
                        st.markdown(f"- **Query Variants Used**: {metrics.get('query_variants', 1)}")
                        st.markdown(f"- **Semantic Score**: {confidence.get('semantic_similarity', 0):.1f}")
                        st.markdown(f"- **Cross-encoder Score**: {confidence.get('cross_encoder', 0):.1f}")

                # Display answer
                st.markdown("### Answer")
                st.markdown(result["answer"])

                # Display source documents
                if result["source_documents"]:
                    st.markdown("### Source Documents")

                    for i, doc in enumerate(result["source_documents"], 1):
                        with st.expander(f"📄 Source {i}"):
                            st.markdown(doc.page_content)

                # Extra Credit Feature: Feedback Loop
                st.markdown("---")
                st.markdown("### Was this helpful?")

                col1, col2, col3 = st.columns(3)

                with col1:
                    if st.button("👍 Helpful", key="helpful_btn"):
                        st.session_state.feedback = "helpful"
                        st.success("Thank you! We'll use this feedback to improve.")
                        _log_feedback(question, "helpful")

                with col2:
                    if st.button("👎 Not Helpful", key="not_helpful_btn"):
                        st.session_state.feedback = "not_helpful"
                        st.warning("Sorry! We'll try to improve our retrieval strategy.")
                        _log_feedback(question, "not_helpful")

                with col3:
                    if st.button("⭐ Excellent!", key="excellent_btn"):
                        st.session_state.feedback = "excellent"
                        st.balloons()
                        st.success("Excellent! Thank you for the positive feedback!")
                        _log_feedback(question, "excellent")

            except Exception as e:
                st.error(f"Error processing query: {e}")

    # Query history (optional)
    st.markdown("---")
    st.markdown("### Tips")
    st.markdown(
        """
        - Ask specific questions about your documents
        - The system will search for relevant context and generate answers
        - View source documents to verify the answers
        - Adjust the number of retrieved documents in the sidebar
        """
    )


if __name__ == "__main__":
    main()
