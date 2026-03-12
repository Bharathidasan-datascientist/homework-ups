"""Document ingestion module for extracting text from PDFs."""
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from a PDF file."""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text


def chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> list[str]:
    """Chunk text intelligently using RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = splitter.split_text(text)
    return chunks


def ingest_documents(document_dir: str = "./documents") -> list[str]:
    """Ingest all PDF documents from a directory."""
    all_chunks = []
    doc_path = Path(document_dir)

    if not doc_path.exists():
        print(f"Creating documents directory at {document_dir}")
        doc_path.mkdir(parents=True, exist_ok=True)
        return all_chunks

    pdf_files = list(doc_path.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in {document_dir}")
        return all_chunks

    for pdf_file in pdf_files:
        print(f"Ingesting {pdf_file.name}...")
        text = extract_text_from_pdf(str(pdf_file))
        chunks = chunk_text(text)
        all_chunks.extend(chunks)
        print(f"  Extracted {len(chunks)} chunks from {pdf_file.name}")

    print(f"Total chunks created: {len(all_chunks)}")
    return all_chunks
