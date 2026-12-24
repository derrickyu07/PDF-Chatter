import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv()  # ← add this at the top

from config import CHROMA_COLLECTION, OPENAI_API_KEY, CHUNK_SIZE, CHUNK_OVERLAP

def get_collection():
    chroma_client = chromadb.PersistentClient(path="../data/chroma_db")
    openai_ef = embedding_functions.OpenAIEmbeddingFunction(
        api_key=OPENAI_API_KEY,
        model_name="text-embedding-3-small"
    )
    return chroma_client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=openai_ef
    )

# Initialize ChromaDB client (persists to disk)
chroma_client = chromadb.PersistentClient(path="../data/chroma_db")

# Use OpenAI embeddings via ChromaDB's built-in embedding function
openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=OPENAI_API_KEY,
    model_name="text-embedding-3-small"
)

collection = chroma_client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    embedding_function=openai_ef
)


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract raw text from all pages of a PDF."""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Split text into overlapping chunks by character count.
    Overlap ensures context isn't lost at chunk boundaries.
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():  # skip whitespace-only chunks
            chunks.append(chunk)
        start += chunk_size - overlap  # slide window with overlap
    return chunks


def ingest_pdf(pdf_path: str) -> int:
    """
    Full ingestion pipeline:
    1. Extract text from PDF
    2. Split into chunks
    3. Embed + store in ChromaDB
    Returns number of chunks stored.
    """
    print(f"Extracting text from {pdf_path}...")
    text = extract_text_from_pdf(pdf_path)

    if not text.strip():
        raise ValueError("No text could be extracted from the PDF.")

    print("Chunking text...")
    chunks = chunk_text(text)
    print(f"Created {len(chunks)} chunks.")

    # Build unique IDs for each chunk (filename + index)
    filename = pdf_path.split("/")[-1].replace(".pdf", "")
    ids = [f"{filename}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"source": pdf_path, "chunk_index": i} for i in range(len(chunks))]

    print("Embedding and storing in ChromaDB...")
    # ChromaDB handles embedding via the openai_ef attached to the collection
    collection = get_collection()
    collection.upsert(
        documents=chunks,
        ids=ids,
        metadatas=metadatas
    )
    print(f"Done. {len(chunks)} chunks stored.")
    return len(chunks)
