from pathlib import Path
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma

KB_DIR = Path("data/knowledge_base")
CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "opspilot_kb"

def build_vector_store():
    if not KB_DIR.exists():
        raise FileNotFoundError(f"Knowledge base folder not found: {KB_DIR}")

    print(f"Loading markdown docs from {KB_DIR}...")
    loader = DirectoryLoader(
        str(KB_DIR),
        glob="*.md",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
    )
    docs = loader.load()
    print(f"Loaded {len(docs)} documents.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=100,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )
    chunks = splitter.split_documents(docs)
    print(f"Split into {len(chunks)} chunks.")

    print("Loading local embedding model (all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

    print(f"Indexing into ChromaDB at '{CHROMA_DIR}' (collection: '{COLLECTION_NAME}')...")
    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
        collection_name=COLLECTION_NAME,
    )
    print("Done! RAG knowledge base is ready.")

if __name__ == "__main__":
    build_vector_store()
