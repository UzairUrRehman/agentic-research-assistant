# 🔍 Agentic Research Assistant

An autonomous, multi-agent AI research system built with **LangGraph**, **Google Gemini**, **ChromaDB**, and **Streamlit**.

Instead of relying on single-prompt LLM generations, this system executes a cyclic, self-correcting research lifecycle: it breaks down a topic into targeted search queries, scrapes and cleans live web articles in parallel, stores text chunks in a local vector database (RAG), drafts a structured technical report with inline citations, and evaluates its own output through an automated peer-review loop.

---

## 🏗️ System Architecture

The core orchestration runs on a stateful **LangGraph** `StateGraph` (`src/agent/graph.py`) with four primary nodes and two conditional routing edges:

```text
                  +--------------------+
                  |       START        |
                  +---------+----------+
                            |
                            v
                  +--------------------+
                  |     plan_node      |  <-- Generates JSON search queries
                  +---------+----------+
                            |
                            v
                  +--------------------+
            +---->|   research_node    |<----+  <-- Tavily search + Multi-threaded Trafilatura scrape
            |     +---------+----------+     |
            |               |                | (Loop < 2 & Sources < 3)
            |               v                |
            |     +--------------------+     |
            |     |should_research_more|-----+
            |     +---------+----------+
            |               | (Enough sources OR max loops reached)
            |               v
            |     +--------------------+
            |     |     write_node     |  <-- ChromaDB RAG retrieval + Structured Markdown draft
            |     +---------+----------+
            |               |
            |               v
            |     +--------------------+
            +-----|   reviewer_node    |  <-- Automated technical quality & citation check
 (NEEDS_REVISION) +---------+----------+
                            | (APPROVED)
                            v
                  +--------------------+
                  |        END         |
                  +--------------------+
```

### Key Architectural Features
* **Bounded Cyclic Execution:** Tracks `research_loops` and `attempted_urls` inside `AgentState` to prevent infinite loops when encountering paywalled or non-text domains (e.g., YouTube, Medium).
* **Parallel Web Scraping:** Uses Python's `concurrent.futures.ThreadPoolExecutor` to fetch and extract clean article text across multiple URLs concurrently, reducing execution time from ~120s to ~20–30s.
* **Clean-Slate Vector Store (RAG):** Programmatically resets the ChromaDB collection on initialization (`delete_collection` / `create_collection`) to prevent cross-topic **context bleed** across consecutive research runs.
* **Self-Correcting Guardrails:** Enforces JSON parsing fallbacks in the planner, structural header checks (`#`, `##`, `Architecture`, `Trade-off`) in the writer, and a dedicated reviewer node that routes weak drafts back for revision.

---

## 🛠️ Tech Stack

* **Orchestration:** [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) (`StateGraph`, conditional edges, typed state)
* **LLM & SDK:** Google Gemini (`gemini-2.5-flash-lite`) via the official [`google-genai`](https://aistudio.google.com/docs/libraries) SDK
* **Web Search:** [Tavily Search API](https://tavily.com/) (`tavily-python`)
* **Content Extraction:** [Trafilatura](https://trafilatura.readthedocs.io/) (HTML parsing & boilerplate removal)
* **Vector Database & Embeddings:** [ChromaDB](https://docs.trychroma.com/) (`PersistentClient`) with `SentenceTransformer` (`all-MiniLM-L6-v2`)
* **User Interface:** [Streamlit](https://streamlit.io/) (Interactive web frontend) & Python CLI

---

## 📂 Project Structure

```text
agentic_research_assistant/
├── src/
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py          # LangGraph nodes, conditional routers, and state schema
│   │   └── llm_client.py     # Google GenAI client wrapper and generation config
│   ├── rag/
│   │   ├── __init__.py
│   │   └── vector_store.py   # Text chunking, ChromaDB initialization, and similarity search
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── fetch.py          # Trafilatura URL downloader and text extractor
│   │   └── search.py         # Tavily web search integration
│   └── ui/
│       ├── __init__.py
│       ├── app.py            # Primary Streamlit web application
│       ├── main.py           # Command-Line Interface (CLI) / secondary entry point
│       ├── inspect_DB.py     # Utility script to inspect stored chunks in ChromaDB
│       └── fakay_DB.py       # Utility script for seeding/testing local ChromaDB data
├── .env.example              # Template for required environment variables
├── .gitignore                # Git ignore rules for secrets and local DBs
├── README.md                 # Project documentation
└── requirements.txt          # Python dependencies
```

---

## 🚀 Getting Started

### 1. Prerequisites
* Python **3.10+** installed
* API Keys for:
  * **Google Gemini API** ([Google AI Studio](https://aistudio.google.com/))
  * **Tavily Search API** ([Tavily](https://tavily.com/))
  * *(Optional)* **Hugging Face Token** ([Hugging Face Settings](https://huggingface.co/settings/tokens)) to prevent unauthenticated rate-limit warnings when loading local embeddings

### 2. Clone the Repository
```bash
git clone [https://github.com/YOUR_USERNAME/agentic-research-assistant.git](https://github.com/YOUR_USERNAME/agentic-research-assistant.git)
cd agentic-research-assistant
```

### 3. Set Up a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables
Create a `.env` file in the root directory and add your API keys:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
HF_TOKEN=your_optional_huggingface_token_here
```

---

## 💻 Usage

### Option A: Run the Streamlit Web UI (Recommended)
Run Streamlit as a Python module from the **root directory** so Python resolves the `src` package cleanly:
```bash
python -m streamlit run src/ui/app.py
```
1. Open the local URL shown in your terminal (`http://localhost:8501`).
2. Enter a research topic (e.g., *"The evolution of LangGraph in 2026"*).
3. Click **Generate Report** and wait ~20–30 seconds for the agent to plan, scrape, write, and review the report.

### Option B: Run via Command Line (CLI)
Trigger the agent directly from the terminal by passing the topic in quotes:
```bash
python main.py "The future of solid state batteries"
```

### Option C: Inspect the Vector Database
Verify what text chunks and source URLs were scraped and stored in ChromaDB during your last run:
```bash
python inspect_db.py
```
