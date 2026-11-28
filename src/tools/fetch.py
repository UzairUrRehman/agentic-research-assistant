import trafilatura



def fetch_page(url: str) -> str:
    """Download a URL and extract text, dropping failed requests immediately."""
    try:
        # trafilatura handles its own timeouts internally, but wrapping it
        # prevents connection resets or SSL errors from crashing the agent.
        download = trafilatura.fetch_url(url)
        if download is None:
            print(f"Skipping! {url}: Server did not respond.")
            return ""

        text = trafilatura.extract(download)
        return text if text else ""

    except Exception as e:
        print(f"Error! fetching {url}: {e}")
        return ""



# if __name__ == '__main__':
        
#     print("Test Fetching")
#     test_url = "https://en.wikipedia.org/wiki/Artificial_intelligence"
#     clean_text = fetch_page(test_url)


# print(f"\nExtracted Text (first 500 chars):\n{clean_text[:500]}")

