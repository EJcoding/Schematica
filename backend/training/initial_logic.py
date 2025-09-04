"""
This logic is sql -> mermaid -> reasoning
1. Generate SQL
2. Convert SQL into Mermaid.js
3. Explain both
"""

from langchain_ollama import ChatOllama  # LLM wrapper for Ollama
from langgraph.graph import StateGraph, END
from typing import TypedDict

# Define the state of your workflow
class SchemaState(TypedDict):
    description: str
    sql: str
    mermaid: str
    reasoning: str

# Initialize Ollama model
llm = ChatOllama(
    model="qwen2.5-coder:1.5b",
    temperature=0.2,            # keep deterministic for code
    streaming=False             # set True if you want tokens streamed
)

# Define node functions
def generate_sql(state: SchemaState) -> SchemaState:
    prompt = f"""Generate SQL CREATE TABLE statements for this app idea:
    {state['description']}
    Only output valid SQL code.
    """
    result = llm.invoke(prompt)
    state["sql"] = result.content
    return state

def generate_mermaid(state: SchemaState) -> SchemaState:
    prompt = f"""Generate Mermaid.js ER diagram code based on this SQL schema:
    {state['sql']}
    Make sure it is valid and up to date Mermaid.js code.
    """
    result = llm.invoke(prompt)
    state["mermaid"] = result.content
    return state

def generate_reasoning(state: SchemaState) -> SchemaState:
    prompt = f"""
    Here is the SQL schema:
    {state['sql']}

    Here is the ER diagram in Mermaid.js:
    {state['mermaid']}

    Explain why this database schema design makes sense and how the ER diagram
    aligns with the SQL schema. Keep the explanation clear and concise.
    """
    result = llm.invoke(prompt)
    state["reasoning"] = result.content
    return state


# Build workflow graph
workflow = StateGraph(SchemaState)

workflow.add_node("sql", generate_sql)
workflow.add_node("mermaid", generate_mermaid)
workflow.add_node("reasoning", generate_reasoning)

workflow.set_entry_point("sql") # Start with SQL generation
workflow.add_edge("sql", "mermaid") # Generate ER diagram from SQL schema
workflow.add_edge("mermaid", "reasoning")   # Generate explanation of schema creation
workflow.add_edge("reasoning", END) # End of workflow

graph = workflow.compile()

# Expose main function to call from API
def generate_schema(description: str) -> dict:
    initial_state: SchemaState = {"description": description}
    final_state = graph.invoke(initial_state)
    return {
        "sql": final_state["sql"],
        "mermaid": final_state["mermaid"],
        "reasoning": final_state["reasoning"]
    }
    
# Test LLM integration in terminal
# python3 backend/design_logic.py
if __name__ == "__main__":
    while True:
        desc = input("\nEnter your app idea (or type 'quit' to exit): ")
        if desc.lower() in ["quit", "exit", "q"]:
            break

        result = generate_schema(desc)

        print("\n=== SQL Output ===")
        print(result["sql"], "\n")

        print("=== Mermaid Output ===")
        print(result["mermaid"], "\n")

        print("=== Reasoning Output ===")
        print(result["reasoning"], "\n")
