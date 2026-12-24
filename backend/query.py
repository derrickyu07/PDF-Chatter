from openai import OpenAI
import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
load_dotenv()  # ← add at the top

from config import CHROMA_COLLECTION, OPENAI_API_KEY, TOP_K, LLM_MODEL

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
# Re-use the same ChromaDB client and collection as ingest.py
chroma_client = chromadb.PersistentClient(path="../data/chroma_db")

openai_ef = embedding_functions.OpenAIEmbeddingFunction(
    api_key=OPENAI_API_KEY,
    model_name="text-embedding-3-small"
)

collection = chroma_client.get_or_create_collection(
    name=CHROMA_COLLECTION,
    embedding_function=openai_ef
)

openai_client = OpenAI(api_key=OPENAI_API_KEY)


def retrieve_chunks(question: str, top_k: int = TOP_K) -> tuple[list[str], list[str]]:
    """
    Embed the question and retrieve the top_k most similar chunks from ChromaDB.
    Returns (documents, sources).
    """
    collection = get_collection()

    results = collection.query(
        query_texts=[question],
        n_results=top_k
    )

    documents = results["documents"][0]   # list of chunk strings
    metadatas = results["metadatas"][0]   # list of metadata dicts
    sources = [m.get("source", "unknown") for m in metadatas]

    return documents, sources


def build_prompt(question: str, context_chunks: list[str]) -> str:
    """
    Inject retrieved chunks into a prompt template.
    The model is instructed to answer only from the provided context.
    """
    context = "\n\n---\n\n".join(context_chunks)
    return f"""You are a helpful assistant. Answer the user's question using ONLY the context provided below.
If the answer is not found in the context, say "I don't have enough information to answer that."

Context:
{context}

Question: {question}

Answer:"""


def query_documents(question: str) -> tuple[str, list[str]]:
    """
    Full query pipeline:
    1. Retrieve relevant chunks from ChromaDB
    2. Build prompt with context
    3. Call LLM and return answer + source references
    """
    print(f"Retrieving chunks for: {question}")
    chunks, sources = retrieve_chunks(question)

    if not chunks:
        return "No relevant documents found. Please ingest a PDF first.", []

    prompt = build_prompt(question, chunks)

    print(f"Calling {LLM_MODEL}...")
    response = openai_client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,  # low temp = more grounded, less creative
        max_tokens=1000
    )

    answer = response.choices[0].message.content.strip()

    # Return unique sources only
    unique_sources = list(dict.fromkeys(sources))

    return answer, unique_sources
