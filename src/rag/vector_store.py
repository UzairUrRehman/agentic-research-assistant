import chromadb
from chromadb.utils import embedding_functions
from src.tools.fetch import fetch_page



# Initialize the model
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

# Creating local persistent storage
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection(
    name="research_chunks",
    embedding_function=embedding_fn
)



def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Splits text into overlapping chunks to preserve sentence boundaries."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks



def add_document(url: str, text: str):
    """Chunks text, embeds it automatically, and stores it in Chroma."""
    if not text:
        return ""
    
    chunks = chunk_text(text)
    ids = [f"{url}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"source": url} for _ in range(len(chunks))]
    
    collection.add(
        documents=chunks,
        metadatas=metadatas,
        ids=ids)
    
    print(f"Added {len(chunks)} chunks from {url} to the DB.")



def query_database(query_str: str, n_results: int = 3) -> str:
    """Embeds the query, retrieves similar chunks, and formats them as context."""
    results = collection.query(query_texts=[query_str], n_results=n_results)
    
    if not results["documents"] or not results["documents"][0]:
        return ""
    
    retrieved_chunks = results["documents"][0]
    sources = results["metadatas"][0]
    
    context = ""
    for idx, chunk in enumerate(retrieved_chunks):
        source_url = sources[idx]["source"]
        context += f"[Source: {source_url}]\n{chunk}\n\n"
        
    return context



# # --- Testing Block ---
# if __name__ == "__main__":
#     test_url = "https://en.wikipedia.org/wiki/Artificial_intelligence"
#     print(f"Fetching {test_url}...")
#     page_text = fetch_page(test_url)
    
#     add_document(test_url, page_text)
    
#     question = "What is deep learning?"
#     print(f"\nQuerying database for: '{question}'...")
#     context = query_database(question, n_results=2)
#     print(f"\n--- RETRIEVED CONTEXT ---\n{context}")