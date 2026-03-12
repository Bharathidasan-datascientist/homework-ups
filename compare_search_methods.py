"""Side-by-side comparison of Semantic Search vs Keyword Search.

This script demonstrates the difference between:
1. SEMANTIC SEARCH (Vector-based) - Current implementation
2. KEYWORD SEARCH (String matching) - Alternative approach

Run this to see which method finds more relevant results.
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv
from document_ingestion import ingest_documents, chunk_text
from vector_store import load_vector_store, get_embeddings
from langchain_huggingface import HuggingFaceEmbeddings
import numpy as np

load_dotenv()


def keyword_search(question: str, chunks: list[str], top_k: int = 4) -> list[tuple]:
    """Simple keyword-based search.

    Finds chunks that match keywords from the question.
    Returns: List of (chunk, relevance_score) tuples
    """
    # Extract keywords (simple approach)
    keywords = [word.lower() for word in question.split() if len(word) > 3]

    results = []
    for chunk in chunks:
        chunk_lower = chunk.lower()
        # Count keyword matches
        match_score = sum(chunk_lower.count(keyword) for keyword in keywords)
        if match_score > 0:
            results.append((chunk, match_score))

    # Sort by relevance (descending)
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_k]


def semantic_search(question: str, chunks: list[str], top_k: int = 4) -> list[tuple]:
    """Vector-based semantic search using embeddings.

    Converts question and chunks to vectors, finds most similar.
    Returns: List of (chunk, similarity_score) tuples
    """
    embeddings_model = get_embeddings()

    # Embed the question
    question_vector = embeddings_model.embed_query(question)
    question_vector = np.array(question_vector)

    # Embed all chunks
    results = []
    for chunk in chunks:
        chunk_vector = embeddings_model.embed_query(chunk)
        chunk_vector = np.array(chunk_vector)

        # Calculate cosine similarity
        similarity = np.dot(question_vector, chunk_vector) / (
            np.linalg.norm(question_vector) * np.linalg.norm(chunk_vector)
        )
        results.append((chunk, float(similarity)))

    # Sort by similarity (descending)
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_k]


def print_comparison(question: str, semantic_results: list, keyword_results: list):
    """Print side-by-side comparison of search results."""

    print("\n" + "=" * 120)
    print("SEMANTIC SEARCH vs KEYWORD SEARCH COMPARISON")
    print("=" * 120)
    print(f"\nQuestion: \"{question}\"\n")

    # Print header
    print(f"{'SEMANTIC SEARCH (Vector-based)':^58} | {'KEYWORD SEARCH (String matching)':^58}")
    print("-" * 120)

    max_results = max(len(semantic_results), len(keyword_results))

    for i in range(max_results):
        # Semantic result
        if i < len(semantic_results):
            chunk, score = semantic_results[i]
            chunk_preview = chunk[:55].replace('\n', ' ')
            semantic_line = f"{i+1}. [{score:.4f}] {chunk_preview}..."
        else:
            semantic_line = ""

        # Keyword result
        if i < len(keyword_results):
            chunk, score = keyword_results[i]
            chunk_preview = chunk[:55].replace('\n', ' ')
            keyword_line = f"{i+1}. [score:{score}] {chunk_preview}..."
        else:
            keyword_line = ""

        print(f"{semantic_line:59} | {keyword_line:59}")

    print("\n" + "=" * 120)

    # Analysis
    print("\nANALYSIS:")
    print("-" * 120)
    print("SEMANTIC SEARCH:")
    print("  ✅ Understands meaning and context")
    print("  ✅ Finds semantically similar chunks (not just keyword matches)")
    print("  ✅ Works with synonyms: 'policies' matches 'rules', 'regulations'")
    print("  ✅ Captures conceptual relationships")
    print("  ✅ Better for natural language questions")
    print(f"  ℹ️  Similarity scores range from 0 (dissimilar) to 1 (identical meaning)")

    print("\nKEYWORD SEARCH:")
    print("  ❌ Only matches exact keywords")
    print("  ❌ Misses synonyms and related terms")
    print("  ❌ Requires keywords to appear in the text")
    print("  ⚠️  May retrieve irrelevant chunks if they contain keywords")
    print(f"  ℹ️  Score = number of keyword occurrences")

    print("\n" + "=" * 120)
    print("\nRECOMMENDATION: Use Semantic Search (current implementation)")
    print("=" * 120 + "\n")


def run_comparison(question: str = None):
    """Run the comparison demo."""
    if question is None:
        question = "What are UPS's compliance and safety policies?"

    print("\nLoading documents...")
    chunks = ingest_documents()

    if not chunks:
        print("No documents found. Please add PDFs to the documents/ folder.")
        return

    print(f"Processing {len(chunks)} chunks...\n")

    # Run both searches
    print("Running SEMANTIC SEARCH (this may take a moment)...")
    semantic_results = semantic_search(question, chunks, top_k=4)

    print("Running KEYWORD SEARCH...")
    keyword_results = keyword_search(question, chunks, top_k=4)

    # Display comparison
    print_comparison(question, semantic_results, keyword_results)

    # Interactive mode
    print("\n" + "=" * 120)
    print("TRY YOUR OWN QUESTIONS")
    print("=" * 120)
    while True:
        user_question = input("\nEnter a question (or 'quit' to exit): ").strip()
        if user_question.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!")
            break

        if user_question:
            semantic_results = semantic_search(user_question, chunks, top_k=4)
            keyword_results = keyword_search(user_question, chunks, top_k=4)
            print_comparison(user_question, semantic_results, keyword_results)


def quick_demo():
    """Quick demo with predefined questions."""
    demo_questions = [
        "What are UPS's compliance policies?",
        "How does UPS manage sustainability?",
        "What is UPS's vehicle strategy?",
        "Tell me about UPS's workforce?",
    ]

    print("\nLoading documents...")
    chunks = ingest_documents()

    if not chunks:
        print("No documents found. Please add PDFs to the documents/ folder.")
        return

    print(f"Processing {len(chunks)} chunks...\n")

    for question in demo_questions:
        print("\n\n")
        semantic_results = semantic_search(question, chunks, top_k=4)
        keyword_results = keyword_search(question, chunks, top_k=4)
        print_comparison(question, semantic_results, keyword_results)

        input("Press Enter to continue to next question...")


if __name__ == "__main__":
    import sys

    print("\n" + "=" * 120)
    print("SEARCH METHOD COMPARISON TOOL")
    print("=" * 120)

    if len(sys.argv) > 1:
        if sys.argv[1] == "--demo":
            print("Running demo with predefined questions...\n")
            quick_demo()
        else:
            question = " ".join(sys.argv[1:])
            print(f"Comparing search methods for: \"{question}\"\n")
            run_comparison(question)
    else:
        print("\nUsage:")
        print("  python3 compare_search_methods.py              # Interactive mode")
        print("  python3 compare_search_methods.py --demo       # Demo with predefined questions")
        print("  python3 compare_search_methods.py 'your question'  # Compare specific question")
        print("\n")
        run_comparison()
