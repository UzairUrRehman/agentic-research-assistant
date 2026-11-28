import streamlit as st
from src.agent.graph import app

# 1. Page Configuration
st.set_page_config(page_title="Agentic Research Assistant", page_icon="🤖", layout="centered")

# 2. Header Sections
st.title(" Agentic Research Assistant")
st.write("Enter a research topic below. The AI agent will plan queries, search the web, read pages, and synthesize a cited report.")

# 3. User Input
topic = st.text_input("Research Topic:", placeholder="e.g., The evolution of LangGraph in 2026")

# 4. Action Trigger
if st.button("Generate Report"):
    if topic.strip():
        # 5. User Experience: Loading state
        with st.spinner("Agent is planning, researching, and writing... This may take 30-60 seconds."):
            
            initial_state = {
                "topic": topic,
                "sources": [],
                "queries": [],
                "report": "",
                "review_status": "",
                "review_feedback": ""
            }
            
            try:
                # Trigger the LangGraph agent
                final_state = app.invoke(initial_state)
                
                # 6. Display Results
                st.success("Report generated and reviewed successfully!")
                st.markdown("---")
                
                # Streamlit's markdown function perfectly renders the LLM's formatted output
                st.markdown(final_state["report"])
                
            except Exception as e:
                st.error(f"An error occurred while running the agent: {e}")
    else:
        st.warning("Please enter a topic to begin.")