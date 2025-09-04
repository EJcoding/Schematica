"""
MVP will be design -> SQL
Potentially add a mock data function
"""

from langchain_ollama import ChatOllama  # LLM wrapper for Ollama
from langgraph.graph import StateGraph, END
from typing import TypedDict

# Initialize Ollama model
llm = ChatOllama(
    model="llama3.1:8b", # or qwen2.5-coder:1.5b
    temperature=0.2,            # keep deterministic for code
    streaming=False             # set True if you want tokens streamed
)

# Define the state of your workflow
class SchemaState(TypedDict):
    description: str
    design: str
    sql: str

# Define node functions
def generate_design(state: SchemaState) -> SchemaState:
    prompt = f"""
    You are a database design expert helping create a schema for the following application idea:
    "{state['description']}"

    Follow these steps for a strong database design:

    STEP 1: GOAL
    - Clearly define the purpose of this database and the main problems it will solve.

    STEP 2: ENTITIES
    - List the main entities (tables) the application needs.
    - For each entity: explain its purpose, essential information (columns), and role in the app.

    STEP 3: ORGANIZATION & RELATIONSHIPS
    - Organize the entities into tables with minimal redundancy.
    - Explain the relationships (one-to-many, many-to-many, etc.) and the business reasons behind them.

    STEP 4: UNIQUENESS & KEYS
    - Identify key attributes (primary keys, foreign keys).
    - Explain how uniqueness is enforced and why it matters.

    STEP 5: NORMALIZATION & DATA RULES
    - Discuss potential redundancy or anomalies and how normalization (1NF, 2NF, 3NF) reduces them.
    - Mention any validation rules, required vs optional information, and naming standards.

    Your output should provide a clear conceptual design rationale that can later be converted into SQL.
    Do NOT write SQL yet — focus on logical design only.
    """

    result = llm.invoke(prompt)
    state["design"] = result.content
    return state

def generate_sql(state: SchemaState) -> SchemaState:
    prompt = f"""
    Transform the following database design into production-ready SQL CREATE statements.
    
    STEP 1: Identify all entities from the design
    STEP 2: For each entity, determine:
    - Primary key field(s)
    - Required fields (NOT NULL)
    - Unique fields (UNIQUE constraint)
    - Appropriate data types and lengths
    STEP 3: Identify foreign key relationships
    STEP 4: Generate clean SQL statements

    SQL STANDARDS:
    - Table names: Use the entity names consistently, keep it singular and PascalCase (ex: User, not users)
    - Field names: Clear, descriptive names
    - Primary keys: Always INT AUTO_INCREMENT PRIMARY KEY and naming should be 'EntityNameID' (ex: UserID, ProductID)
    - Foreign keys: INT with FOREIGN KEY constraint and REFERENCES and match referenced table's primary key name
    - Text fields: VARCHAR for limited text, TEXT for long content
    - Numbers: DECIMAL(10,2) for money, INT for counts/IDs
    - Required fields: Add NOT NULL constraint
    - Unique fields: Add UNIQUE constraint
    - Dates: DATE for dates, DATETIME for timestamps
    - Timestamps: Add created_at and updated_at to every table
    - Boolean: BOOLEAN or TINYINT(1)

    EXAMPLE FORMAT:
    CREATE TABLE EntityName (
        EntityID INT AUTO_INCREMENT PRIMARY KEY,
        RequiredField VARCHAR(100) NOT NULL,
        UniqueField VARCHAR(255) UNIQUE,
        OptionalField TEXT,
        ForeignKeyField INT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        FOREIGN KEY (ForeignKeyField) REFERENCES OtherTable(OtherID)
    );

    MANDATORY REQUIREMENTS:
    - Every table MUST have AUTO_INCREMENT on primary key
    - Every table MUST include created_at and updated_at timestamp fields
    - Use the exact timestamp syntax shown in the example

    Database design:
    {state['design']}
    
    Generate executable SQL statements:
    """
    
    result = llm.invoke(prompt)
    state["sql"] = clean_sql_output(result.content)
    return state

# Help clean SQL output
def clean_sql_output(content: str) -> str:
    # Remove any markdown code blocks
    if "```sql" in content:
        content = content.split("```sql")[1].split("```")[0]
    elif content.startswith("```"):
        content = content.split("```")[1]
    
    # Clean up common issues
    lines = []
    for line in content.split('\n'):
        line = line.strip()
        if line and not line.startswith('--') or line.startswith('-- Create'):
            lines.append(line)
    
    return '\n'.join(lines).strip()

# Build workflow graph
workflow = StateGraph(SchemaState)

workflow.add_node("design", generate_design)
workflow.add_node("sql", generate_sql)

workflow.set_entry_point("design") # Start with design generation
workflow.add_edge("design", "sql") # Generate SQL from design
workflow.add_edge("sql", END) # End of workflow

graph = workflow.compile()

# Expose main function to call from API
def generate_schema(description: str) -> dict:
    initial_state: SchemaState = {"description": description}
    final_state = graph.invoke(initial_state)
    return {
        "design": final_state["design"],
        "sql": final_state["sql"],
    }
    
# Test LLM integration in terminal
# python3 backend/mvp.py
if __name__ == "__main__":
    while True:
        desc = input("\nEnter your app idea (or type 'quit' to exit): ")
        if desc.lower() in ["quit", "exit", "q"]:
            break

        result = generate_schema(desc)

        print("=== design Output ===")
        print(result["design"], "\n")
        
        print("\n=== SQL Output ===")
        print(result["sql"], "\n")