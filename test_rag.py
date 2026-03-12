"""Test script for the RAG system without Streamlit."""
import os
from pathlib import Path
from dotenv import load_dotenv
from rag_pipeline import RAGPipeline


def main():
    """Test the RAG pipeline."""
    load_dotenv()

    vector_store_dir = "./chroma_db"

    # Initialize pipeline
    print("Initializing RAG pipeline...")
    pipeline = RAGPipeline(vector_store_dir=vector_store_dir)

    # Check if vector store exists
    if Path(vector_store_dir).exists():
        print("Loading existing vector store...")
        pipeline.load_existing_store()
    else:
        print("Building vector store from documents...")
        pipeline.ingest_and_build()

    # Test queries
    test_questions = [
        "What are the main components of the implementation?",
        "How does the document ingestion work?",
        "What LLM model is being used?",
    ]

    print("\n" + "="*60)
    print("Testing RAG Pipeline")
    print("="*60)

    for i, question in enumerate(test_questions, 1):
        print(f"\n[Query {i}] {question}")
        print("-" * 60)

        try:
            result = pipeline.query(question)
            print(f"Answer: {result['answer']}")

            if result["source_documents"]:
                print(f"\nSources ({len(result['source_documents'])} chunks):")
                for j, doc in enumerate(result["source_documents"], 1):
                    print(f"\n  Source {j}:")
                    print(f"  {doc.page_content[:150]}...")

        except Exception as e:
            print(f"Error: {e}")

    print("\n" + "="*60)
    print("Test complete!")
    print("="*60)


if __name__ == "__main__":
    main()
