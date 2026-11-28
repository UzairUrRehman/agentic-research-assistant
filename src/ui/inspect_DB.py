import chromadb

def inspect_database():
    # Connecting directly to the physical folder.
    client = chromadb.PersistentClient(path="./chroma_db")
    
    try:
        # Getting the existing collection
        collection = client.get_collection(name="research_chunks")
        
        # retrieving the data.
        data = collection.get(limit=3)
        
        total_chunks = collection.count()
        print(f"DATABASE STATUS: {total_chunks} total chunks currently saved.\n")
        
        if total_chunks == 0:
            print("The database is currently empty.")
            return

        print("--- SAMPLE OF STORED DATA (First 3 chunks) ---\n")
        
        # Looping through the parallel lists Chroma returns
        for i in range(len(data['ids'])):
            print(f"CHUNK ID: {data['ids'][i]}")
            print(f"SOURCE URL: {data['metadatas'][i]['source']}")
            
            # Printing only the first 300 characters of the text chunk to keep it readable
            text_preview = data['documents'][i][:300].replace('\n', ' ')
            print(f"📄 TEXT DATA: {text_preview}...\n")
            
    except Exception as e:
        print(f"Error accessing database: {e}. Are you sure you have run the agent at least once?")

if __name__ == "__main__":
    inspect_database()