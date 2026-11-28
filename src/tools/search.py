import os
from tavily import TavilyClient
from dotenv import load_dotenv

load_dotenv()

tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

def search_web(query: str, max_results: int = 3) -> list[str]:
    """
    Searches the web using Tavily and returns a list of URLs.
    """
    try:
        # Execute the search
        response = tavily_client.search(query=query, max_results=max_results)
        
        # Extract just the URLs from the response dictionaries
        urls = [result["url"] for result in response.get("results", [])]
        return urls
        
    except Exception as e:
        print(f"Error during web search for '{query}': {e}")
        return []


    # --- Testing Block ---
# if __name__ == "__main__":
#     print("Testing Tavily Search...")
#     test_urls = search_web("What is LangGraph?")
#     print(f"Found URLs: {test_urls}")