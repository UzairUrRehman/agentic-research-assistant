import chromadb

client = chromadb.PersistentClient(path = "./chroma_db")

collection = client.get_collection(name="research_chunks")

data = collection.get(limit=3)

for i in range(len(data['ids'])):
            print(f"CHUNK ID: {data['ids'][i]}")
            print(f"SOURCE URL: {data['metadatas'][i]['source']}")
            
            # Printing only the first 300 characters of the text chunk to keep it readable
            text_preview = data['documents'][i][:300].replace('\n', ' ')
            print(f"📄 TEXT DATA: {text_preview}...\n")