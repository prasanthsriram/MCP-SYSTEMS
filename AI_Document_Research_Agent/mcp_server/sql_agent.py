
import json
import os
import re

from langchain_google_genai import ChatGoogleGenerativeAI

from mcp_server.postgres_client import call_postgres_tool


def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        ),
        temperature=0
    )


def get_database_schema():
    """
    Discover allowlisted tables and their columns through MCP.
    """

    table_result = call_postgres_tool(
        "list_database_tables"
    )

    if not table_result.get("success"):
        raise RuntimeError(
            table_result.get(
                "error",
                "Unable to list database tables"
            )
        )

    tables = table_result.get("tables", [])

    if not tables:
        raise RuntimeError(
            "No tables are allowlisted. "
            "Check POSTGRES_ALLOWED_TABLES in .env."
        )

    schema_details = []

    for table_name in tables:

        description = call_postgres_tool(
            "describe_table",
            {"table_name": table_name}
        )

        if not description.get("success"):
            raise RuntimeError(
                f"Could not describe table: {table_name}"
            )

        schema_details.append({
            "table": table_name,
            "columns": description.get("columns", [])
        })

    return table_result.get("schema", "public"), schema_details


def generate_sql(question, schema_name, schema_details):
    """
    Generate one SELECT statement using discovered database schema.
    """

    schema_text = json.dumps(
        schema_details,
        indent=2
    )

    prompt = f"""
You are a PostgreSQL SQL query generator.

User question:
{question}

Database schema:
{schema_name}

Available tables and columns:
{schema_text}

Rules:
1. Generate exactly one PostgreSQL SELECT statement.
2. Use only the tables and columns listed above.
3. Always use schema-qualified table names.
4. Do not generate INSERT, UPDATE, DELETE, DROP, ALTER,
   CREATE, TRUNCATE, or any other modifying statement.
5. Do not invent table names or column names.
6. Use PostgreSQL date and aggregate functions when required.
7. Return SQL only, without explanations or Markdown.
8. Do not use WITH or CTE statements.
9. Do not query unrelated tables.
"""

    response = get_llm().invoke(prompt)

    content = response.content

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    sql = str(content).strip()

    # Remove Markdown code fences if Gemini returns them.
    sql = re.sub(
        r"^```(?:sql)?\s*|\s*```$",
        "",
        sql,
        flags=re.IGNORECASE
    ).strip()

    if not sql.upper().startswith("SELECT"):
        raise ValueError(
            "Gemini did not generate a valid SELECT statement."
        )

    return sql


def execute_database_question(question):
    """
    Complete PostgreSQL MCP question-answering workflow.
    """

    schema_name, schema_details = get_database_schema()

    sql = generate_sql(
        question,
        schema_name,
        schema_details
    )

    # Execute through the existing MCP server.
    db_result = call_postgres_tool(
        "execute_readonly_query",
        {"sql": sql}
    )

    if not db_result.get("success"):
        raise RuntimeError(
            db_result.get(
                "error",
                "PostgreSQL query execution failed"
            )
        )

    rows = db_result.get("data", [])

    # Ask Gemini to explain only the returned database records.
    answer_prompt = f"""
Answer the user's question using only the PostgreSQL results below.

Question:
{question}

Executed SQL:
{sql}

Database results:
{json.dumps(rows, indent=2, default=str)}

Rules:
- Do not invent values.
- Do not use external knowledge to fill missing database values.
- If the result is empty, clearly say that no matching records were found.
- Explain the result clearly.
- Include relevant totals and comparisons where applicable.
"""

    answer_response = get_llm().invoke(answer_prompt)

    answer = answer_response.content

    if isinstance(answer, list):
        answer = "\n".join(
            item.get("text", "")
            for item in answer
            if isinstance(item, dict)
        )

    source = {
        "id": "DB1",
        "document": ", ".join(
            item["table"] for item in schema_details
        ),
        "sql": sql,
        "content": json.dumps(
            db_result,
            indent=2,
            default=str
        )
    }

    return {
        "answer": str(answer),
        "sources": [source],
        "warnings": [],
        "route": "postgresql_mcp"
    }
