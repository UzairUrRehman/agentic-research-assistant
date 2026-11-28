from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
import json
from src.agent.llm_client import call_llm
from src.tools.search import search_web
from src.tools.fetch import fetch_page
from src.rag.vector_store import add_document, query_database
from concurrent.futures import ThreadPoolExecutor



# main blue print
class AgentState(TypedDict):
    topic: str
    queries: List[str]
    sources: List[str]
    report: str
    review_status: str
    review_feedback: str
    # --- FIELDS FOR SAFETY ---
    research_loops: int
    attempted_urls: List[str]



def plan_node(state: AgentState):
    print(f"PLANNING FOR TOPIC: {state['topic']}")
    
    system_prompt = (
        "You are a research planner. Given a topic, output a JSON list of "
        "2 specific Google search queries to investigate the topic. "
        "Example output: [\"first query\", \"second query\"]. "
        "Do not output any other conversational text or markdown blocks, only the JSON list."
    )
    user_prompt = f"Topic: {state['topic']}"
    
    print("Calling Gemini API to generate queries.")
    response = call_llm(user_prompt=user_prompt, system_prompt=system_prompt)
    
    # Converting the string response into a Python list
    try:
        
        clean_response = response.strip().strip("```json").strip("```").strip()
        queries = json.loads(clean_response)
    except Exception as e:
        print(f"Failed to parse LLM response: {response}")
        # Fallback to the original topic if the LLM fails
        queries = [state["topic"]] 
        
    print(f"Generated Queries: {queries}")
    
    return {"queries": queries}



def research_node(state: AgentState):
    print("\n----------RESEARCHING----------")
    current_sources = state.get("sources", [])
    attempted_urls = state.get("attempted_urls", [])
    loops = state.get("research_loops", 0)
    
    all_urls = []
    
    # Gathering URLs, ignoring ones already tried and known bad domains
    for query in state["queries"]:
        print(f"Searching web for: {query}")
        urls = search_web(query, max_results=3) 
        
        for url in urls:
            is_bad_domain = "youtube.com" in url
            if url not in attempted_urls and url not in all_urls and not is_bad_domain:
                all_urls.append(url)

    def process_url(url):
        print(f"Fetching content from: {url}")
        page_text = fetch_page(url)
        if page_text:
            add_document(url, page_text)
            return url
        return None

    # Fetching pages in parallel
    print(f"Launching parallel fetch for {len(all_urls)} NEW URLs...")
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = executor.map(process_url, all_urls)

    # Updating memory with successes and attempts
    for original_url, success_url in zip(all_urls, results):
        attempted_urls.append(original_url) # Mark as attempted whether it worked or not
        if success_url:
            current_sources.append(success_url)
                
    return {
        "sources": current_sources, 
        "attempted_urls": attempted_urls,
        "research_loops": loops + 1  
    }



def write_node(state: AgentState):
    print("\n----------WRITING REPORT----------")
    topic = state["topic"]
    
    print("Retrieving context from database...")
    context = query_database(topic, n_results=6)
    
    system_prompt = (
        "You are an expert technical writer and AI researcher. "
        "Draft a high-quality, comprehensive research report in Markdown on the provided topic.\n\n"
        "STRICT REQUIREMENTS:\n"
        "1. Include a Title (# Header) and distinct sub-sections (## Headers).\n"
        "2. Include an Introduction, Core Architecture, Comparison/Trade-offs, and Security/Future Outlook.\n"
        "3. Ground all statements strictly in the provided context.\n"
        "4. Include inline source citations using the exact URLs provided in the context.\n"
        "5. Use a Markdown table where appropriate for side-by-side comparisons."
    )
    user_prompt = f"Topic: {topic}\n\nContext:\n{context}"
    
    print("Calling Gemini to draft the final report...")
    report = call_llm(user_prompt, system_prompt, temperature=0.2)
    
    # Structural verification check
    if not verify_report_structure(report):
        print("\nWARNING!, Report missing expected sections. Retrying generation with stronger constraints...")
        strict_user_prompt = user_prompt + "\n\nCRITICAL: Ensure you include clear '## Architecture' and '## Trade-offs' headers."
        report = call_llm(strict_user_prompt, system_prompt, temperature=0.1)
        
    return {"report": report}



def should_research_more(state: AgentState):
    print("\n----------CHECKING SOURCES----------")

    sources = state.get("sources", [])
    loops = state.get("research_loops", 0)

    # Bounded execution: If we don't have enough sources, but we haven't hit the limit
    if len(sources) < 3 and loops < 2:
        print(f"Not enough sources ({len(sources)}). Loop {loops}/2. Routing back to research.")
        return "research_node"
    
    # If we hit the limit, force it to move on with whatever it has
    if len(sources) < 3:
        print(f"Max research loops reached! Forcing move to write with {len(sources)} sources.")
    else:
        print("Enough sources found! Moving to write.")
        
    return "write_node"



def verify_report_structure(report_text: str) -> bool:
    """Checks if the generated report contains essential sections."""
    required_keywords = ["# ", "## ", "Trade-off", "Architecture"]
    return all(keyword.lower() in report_text.lower() for keyword in required_keywords)



def reviewer_node(state: AgentState):
    print("\n----------REVIEWING REPORT----------")
    report = state["report"]
    
    system_prompt = (
        "You are an academic peer reviewer evaluating a research draft. "
        "Assess if the report is well-structured, contains citations, and thoroughly covers the topic.\n"
        "Respond with EXACTLY 'APPROVED' on the first line if it meets high technical standards.\n"
        "If it lacks detail or citations, respond with 'NEEDS_REVISION' on line 1 followed by brief feedback."
    )
    user_prompt = f"Topic: {state['topic']}\n\nDraft Report:\n{report}"
    
    print("Calling Gemini to review the report draft...")
    # call_llm
    review_response = call_llm(user_prompt, system_prompt, temperature=0.1)
    
    if "APPROVED" in review_response.upper():
        print("Reviewer Verdict: APPROVED")
        return {"review_status": "APPROVED", "review_feedback": ""}
    else:
        print(f"Reviewer Verdict: NEEDS_REVISION")
        print(f"Feedback: {review_response}")
        return {"review_status": "NEEDS_REVISION", "review_feedback": review_response}



def should_finalize(state: AgentState):
    if state.get("review_status") == "APPROVED":
        print("Report approved! Finalizing execution...")
        return END
    else:
        print("Revision required. Routing back to writer...")
        return "write_node"


    
builder = StateGraph(AgentState)

# Adding ALL nodes
builder.add_node("plan_node", plan_node)
builder.add_node("research_node", research_node)
builder.add_node("write_node", write_node)
builder.add_node("reviewer_node", reviewer_node)

# Connecting the linear start sequence
builder.add_edge(START, "plan_node")
builder.add_edge("plan_node", "research_node")

# Adding the conditional loop for research
builder.add_conditional_edges(
    "research_node", 
    should_research_more,
    {
        "research_node": "research_node",
        "write_node": "write_node"
    }
)

# Connecting the writer to the reviewer
builder.add_edge("write_node", "reviewer_node")

# Adding the conditional loop for the reviewer with an explicit path map
builder.add_conditional_edges(
    "reviewer_node", 
    should_finalize,
    {
        "write_node": "write_node",
        END: END
    }
)

# Compiling the final application
app = builder.compile()



# Graph Visualization Block
if __name__ == "__main__":
    print("Saving graph visualization...")
    try:
        
        graph_image_bytes = app.get_graph().draw_mermaid_png()
        
        with open("agent_architecture.png", "wb") as f:
            f.write(graph_image_bytes)

            
        print("Graph saved successfully! Open 'agent_architecture.png' to verify.")
    except Exception as e:
        print(f"Could not save graph image: {e}")



# if __name__ == "__main__":
#     initial_state = {"topic": "The future of AI agents", "sources": []}
#     #print("Starting the Agent Graph...\n")
#     result = app.invoke(initial_state)
#     #print("\n--- FINAL STATE ---")
#     print(result['report'])