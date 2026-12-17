
import json
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate


def route_question(question):

    llm = ChatGoogleGenerativeAI(
        model=os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        ),
        temperature=0
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
You are the intelligent routing component
of an AI Document Research Agent.

Select the best route for the user's question.

Available routes:

1. postgres
   Use when the question requires querying
   structured PostgreSQL database records.

2. rag
   Use when the question requires searching
   uploaded PDF, DOCX, XLSX or TXT documents.

3. hybrid
   Use when the question genuinely requires
   information from BOTH PostgreSQL and
   uploaded documents.

4. clarify
   Use when the question is ambiguous and
   you cannot confidently identify the source.

Rules:
- Understand the user's intent, not just keywords.
- Calendar questions must use postgres when
  calendar data is available in PostgreSQL.
- Questions about uploaded policies, reports,
  contracts and document content use rag.
- Do not answer the question yourself.
- Do not generate SQL.
- Return only valid JSON.

Required JSON format:

{{
    "route": "postgres",
    "reason": "The question requires calendar database records."
}}
"""
        ),
        (
            "human",
            "{question}"
        )
    ])

    response = llm.invoke(
        prompt.format_messages(question=question)
    )

    content = response.content

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    content = str(content).strip()

    # Remove Markdown fences if returned.
    if content.startswith("```"):
        content = content.split("\n", 1)[1]
        content = content.rsplit("```", 1)[0]

    decision = json.loads(content)

    allowed_routes = {
        "postgres",
        "rag",
        "hybrid",
        "clarify"
    }

    if decision.get("route") not in allowed_routes:
        raise ValueError("Invalid routing decision")

    return decision
