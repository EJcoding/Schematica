"""
This logic is design -> SQL -> ASCII schema visual
1. AI produces a schema design rationale first (tables, relationships, entities in words).
2. Generate SQL from the design text.
3. Generate ASCII visual diagram from the SQL.
"""

from langchain_ollama import ChatOllama  # LLM wrapper for Ollama
from langgraph.graph import StateGraph, END
from typing import TypedDict

# Initialize Ollama model
llm = ChatOllama(
    model="qwen2.5-coder:1.5b",
    temperature=0.2,            # keep deterministic for code
    streaming=False             # set True if you want tokens streamed
)

# Define the state of your workflow
class SchemaState(TypedDict):
    description: str
    design: str
    sql: str
    visual: str

# Define node functions
def generate_design(state: SchemaState) -> SchemaState:
    prompt = f"""
    You are a database design expert that helps users create a database schema for their applications.
    Help this user with their application: {state['description']}

    WHAT DATA TO STORE:
    Identify the main types of information this application needs to manage.

    ENTITY BREAKDOWN:
    For each major data entity:
    - Name and purpose
    - Essential information it must contain
    - Role in the overall application

    HOW ENTITIES CONNECT:
    - Which entities have relationships with others?
    - What type of connections exist?
    - Business reasons for each connection

    DATA RULES & STANDARDS:
    - Uniqueness requirements and why
    - Required vs optional information
    - Validation rules and constraints
    - Naming and organization standards

    Provide a clear conceptual foundation that explains the design behind the database structure.
    No code or technical syntax - focus on the logical design rationale.
    """
    
    result = llm.invoke(prompt)
    state["design"] = result.content
    return state

def generate_sql(state: SchemaState) -> SchemaState:
    prompt = f"""
    Transform the following database design into SQL CREATE TABLE statements.
    
    STEP 1: Identify all entities from the design
    STEP 2: For each entity, determine:
    - Primary key field(s)
    - Required fields (NOT NULL)
    - Unique fields (UNIQUE constraint)
    - Appropriate data types and lengths
    STEP 3: Identify foreign key relationships
    STEP 4: Generate clean SQL statements

    SQL STANDARDS:
    - Table names: Use the entity names consistently
    - Field names: Clear, descriptive names
    - Primary keys: Always INT with PRIMARY KEY constraint
    - Foreign keys: INT with FOREIGN KEY constraint and REFERENCES
    - Text fields: VARCHAR for limited text, TEXT for long content
    - Numbers: DECIMAL(10,2) for money, INT for counts/IDs
    - Required fields: Add NOT NULL constraint
    - Unique fields: Add UNIQUE constraint

    EXAMPLE FORMAT:
    CREATE TABLE EntityName (
        EntityID INT PRIMARY KEY,
        RequiredField VARCHAR(100) NOT NULL,
        UniqueField VARCHAR(255) UNIQUE,
        OptionalField TEXT,
        ForeignKeyField INT,
        FOREIGN KEY (ForeignKeyField) REFERENCES OtherTable(OtherID)
    );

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

def generate_visual(state: SchemaState) -> SchemaState:
    prompt = f"""
    Convert the SQL schema to a clean ASCII tree diagram. Follow this EXACT format:

    FORMATTING EXAMPLE:
    USERS
        ├── user_id INT (PK)
        ├── username VARCHAR(255) (UNIQUE)
        └── email VARCHAR(255)
    ORDERS
        ├── order_id INT (PK)
        ├── user_id INT (FK → USERS.user_id)
        └── total_amount DECIMAL(10,2)

    CRITICAL RULES:
    1. Table names: ALL CAPS, no indentation
    2. Extract table names EXACTLY as they appear in the SQL CREATE TABLE statements, NEVER rename or substitute table names.
    3. Columns: Single space + tree character + space + format
    4. Column format: column_name DATATYPE (constraint)
    5. Primary Key: (PK) - NOT "PRIMARY KEY"
    6. Foreign Key: (FK → TARGET_TABLE.target_column) - NOT full SQL syntax
    7. Use ├── for all columns EXCEPT the very last column in each table
    8. Use └── ONLY for the final column of each table
    9. Do NOT include SQL constraint syntax like "FOREIGN KEY (col) REFERENCES"
    10. Do NOT include "NOT NULL" unless it's a unique business constraint

    DATATYPE SIMPLIFICATION:
    - Keep VARCHAR(n), DECIMAL(p,s) as-is
    - Use INT for all integer types
    - Use TEXT for long text fields
    - Use DATE for dates

    SQL Schema:
    {state['sql']}

    Output ONLY the ASCII diagram followed by this key:

    Key:
    - PK = Primary Key
    - FK = Foreign Key (points to referenced table.column)
    """
    
    result = llm.invoke(prompt)
    state["visual"] = result.content
    # state["visual"] = clean_and_fix_ascii(result.content)
    return state

def clean_and_fix_ascii(content: str) -> str:
    """Enhanced cleaning with FK conversion and constraint fixing"""
    lines = []
    current_table_lines = []
    
    for line in content.split('\n'):
        line = line.strip()
        if not line:
            continue
            
        # Skip lines that are clearly SQL syntax we don't want
        if line.startswith('FOREIGN KEY') or line.startswith('CREATE TABLE'):
            continue
            
        if not line.startswith(' ') and 'Key:' not in line and not line.startswith('-'):
            # Process previous table if exists
            if current_table_lines:
                lines.extend(fix_table_formatting(current_table_lines))
                current_table_lines = []
            
            # Table name - clean and uppercase
            table_name = line.upper().replace(':', '').replace('TABLE', '').strip()
            if table_name:
                current_table_lines.append(table_name)
                
        elif line.startswith(' ') and ('├──' in line or '└──' in line):
            # Column line - clean up
            cleaned_line = clean_column_line(line)
            if cleaned_line:
                current_table_lines.append(cleaned_line)
                
        elif line.startswith('Key:') or line.startswith('- '):
            # Key section
            if current_table_lines:
                lines.extend(fix_table_formatting(current_table_lines))
                current_table_lines = []
            lines.append(line)
    
    # Process final table
    if current_table_lines:
        lines.extend(fix_table_formatting(current_table_lines))
    
    # Add key if missing
    if not any('Key:' in line for line in lines):
        lines.extend([
            '',
            'Key:',
            '- PK = Primary Key',
            '- FK = Foreign Key (points to referenced table.column)',
            '- Indented fields belong to the table above'
        ])
    
    return '\n'.join(lines)

def clean_column_line(line: str) -> str:
    """Clean up individual column lines"""
    # Remove extra whitespace and normalize
    line = ' '.join(line.split())
    
    # Convert SQL FK syntax to clean notation
    if 'FOREIGN KEY' in line.upper():
        return None  # Skip SQL FK lines
    
    # Fix common constraint issues
    line = line.replace('PRIMARY KEY', '(PK)')
    line = line.replace('NOT NULL', '')
    
    # Extract FK references from context if needed
    # This is a simplified approach - you might want to enhance this
    if 'REFERENCES' in line.upper():
        # Try to extract clean FK notation
        parts = line.split('REFERENCES')
        if len(parts) == 2:
            col_part = parts[0].strip()
            ref_part = parts[1].strip().replace('(', '.').replace(')', '')
            line = f"{col_part} (FK → {ref_part})"
    
    return line

def fix_table_formatting(table_lines: list) -> list:
    """Fix formatting for a single table"""
    if not table_lines:
        return []
    
    fixed_lines = [table_lines[0]]  # Table name
    column_lines = table_lines[1:]
    
    if not column_lines:
        return fixed_lines
    
    # Fix tree characters
    for i, line in enumerate(column_lines):
        if i == len(column_lines) - 1:
            # Last column - should use └──
            line = line.replace('├──', '└──')
            if '└──' not in line and '├──' not in line:
                line = ' └── ' + line.strip()
        else:
            # Not last column - should use ├──
            line = line.replace('└──', '├──')
            if '├──' not in line and '└──' not in line:
                line = ' ├── ' + line.strip()
        
        fixed_lines.append(line)
    
    return fixed_lines


# Build workflow graph
workflow = StateGraph(SchemaState)

workflow.add_node("design", generate_design)
workflow.add_node("sql", generate_sql)
workflow.add_node("visual", generate_visual)

workflow.set_entry_point("design") # Start with design generation
workflow.add_edge("design", "sql") # Generate SQL from design
workflow.add_edge("sql", "visual") # Generate schema diagram from SQL
workflow.add_edge("visual", END) # End of workflow

graph = workflow.compile()

# Expose main function to call from API
def generate_schema(description: str) -> dict:
    initial_state: SchemaState = {"description": description}
    final_state = graph.invoke(initial_state)
    return {
        "design": final_state["design"],
        "sql": final_state["sql"],
        "visual": final_state["visual"]
    }
    
# Test LLM integration in terminal
# python3 backend/qwen_logic.py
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

        print("=== Visual Output ===")
        print(result["visual"], "\n")
