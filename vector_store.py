"""Vector store setup using ChromaDB and HuggingFace embeddings."""
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from pathlib import Path


def get_embeddings():
    """Initialize HuggingFace embeddings with a powerful model."""
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )
    return embeddings


def create_vector_store(chunks: list[str], persist_dir: str = "./chroma_db") -> Chroma:
    """Create a vector store from document chunks."""
    embeddings = get_embeddings()

    vector_store = Chroma.from_texts(
        texts=chunks,
        embedding=embeddings,
        persist_directory=persist_dir,
        collection_name="documents"
    )

    vector_store.persist()
    print(f"Vector store created with {len(chunks)} chunks at {persist_dir}")
    return vector_store


def load_vector_store(persist_dir: str = "./chroma_db") -> Chroma:
    """Load an existing vector store."""
    if not Path(persist_dir).exists():
        raise ValueError(f"Vector store not found at {persist_dir}")

    embeddings = get_embeddings()
    vector_store = Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings,
        collection_name="documents"
    )
    print(f"Vector store loaded from {persist_dir}")
    return vector_store
