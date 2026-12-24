import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ChromaDB
CHROMA_COLLECTION = "documents"

# Chunking
CHUNK_SIZE = 1500       # characters per chunk
CHUNK_OVERLAP = 150     # character overlap between chunks

# Retrieval
TOP_K = 4               # number of chunks to retrieve per query

# LLM
LLM_MODEL = "gpt-4o"
