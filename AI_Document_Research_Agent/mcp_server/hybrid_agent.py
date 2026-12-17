
import json
import re
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from qa_engine import get_answer
from mcp_server.sql_agent import execute_database_question


def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        ),
        temperature=0
    )


def response_to_text(response):
    """Convert Gemini response content into plain text."""

    content = response.content

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    return str(content).strip()


def parse_json_response(content):
    """Parse JSON, including responses wrapped in Markdown fences."""

    content = content.strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(
        r"\s*```$",
        "",
        content
    )

    return json.loads(content)


def decompose_question(question):
    """
    Split a user's message into individual questions
    and assign each question to RAG or PostgreSQL.
    """

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
You are a question decomposition component
for an AI Document Research Agent.

The application has two information sources:

1. rag
   Uploaded PDF, DOCX, XLSX and TXT documents.

2. postgres
   Structured PostgreSQL database records,
   including company calendar data.

Your task is to split the user's message into
independent, answerable questions.

Rules:

- Preserve the original meaning of every question.
- Do not answer the questions.
- Do not generate SQL.
- Do not invent additional questions.
- Do not send a question to both sources unless
  that question genuinely needs information from both.
- Assign document-related questions to rag.
- Assign structured database and calendar questions
  to postgres.
- If a message contains multiple questions, create
  one task for each independent question.
- If one question genuinely requires both sources,
  create two tasks with the same question, one for
  rag and one for postgres.
- Keep the original order of the questions.
- Return only valid JSON.

Required JSON format:

{{
    "tasks": [
        {{
            "question": "What are the financial highlights?",
            "route": "rag"
        }},
        {{
            "question": "How many weekend days were there in 2024?",
            "route": "postgres"
        }}
    ]
}}
"""
        ),
        (
            "human",
            "{question}"
        )
    ])

    response = get_llm().invoke(
        prompt.format_messages(question=question)
    )

    decision = parse_json_response(
        response_to_text(response)
    )

    tasks = decision.get("tasks")

    if not isinstance(tasks, list) or not tasks:
        raise ValueError(
            "Gemini could not identify individual questions."
        )

    validated_tasks = []

    for task in tasks:

        if not isinstance(task, dict):
            raise ValueError("Invalid task returned by Gemini.")

        sub_question = str(
            task.get("question", "")
        ).strip()

        route = str(
            task.get("route", "")
        ).strip().lower()

        if not sub_question:
            raise ValueError(
                "Gemini returned an empty question."
            )

        if route not in {"rag", "postgres"}:
            raise ValueError(
                f"Invalid hybrid task route: {route}"
            )

        validated_tasks.append({
            "question": sub_question,
            "route": route
        })

    return validated_tasks


def remap_source_ids(answer, sources, counters):
    """
    Make source IDs unique across multiple RAG and
    PostgreSQL executions and update citations in answers.
    """

    answer = str(answer)

    for source in sources:

        old_id = source.get("id")

        if not old_id:
            continue

        if old_id.startswith("DB"):
            counters["DB"] += 1
            new_id = f"DB{counters['DB']}"

        elif old_id.startswith("S"):
            counters["S"] += 1
            new_id = f"S{counters['S']}"

        else:
            continue

        # Replace citations such as [S1] or [DB1].
        answer = re.sub(
            rf"\[{re.escape(old_id)}\]",
            f"[{new_id}]",
            answer
        )

        source["id"] = new_id

    return answer


def execute_hybrid_questions(question, vector_store):
    """
    Execute each decomposed question against its
    assigned source and combine the results.
    """

    tasks = decompose_question(question)

    combined_sections = []
    combined_sources = []
    combined_warnings = []

    counters = {
        "S": 0,
        "DB": 0
    }

    for index, task in enumerate(tasks, start=1):

        sub_question = task["question"]
        route = task["route"]

        try:

            if route == "rag":

                if vector_store is None:
                    raise RuntimeError(
                        "No uploaded documents are available for RAG."
                    )

                result = get_answer(
                    vector_store,
                    sub_question
                )

            elif route == "postgres":

                result = execute_database_question(
                    sub_question
                )

            else:
                continue

            answer = result.get(
                "answer",
                "No answer was returned."
            )

            sources = result.get("sources", [])
            warnings = result.get("warnings", [])

            answer = remap_source_ids(
                answer,
                sources,
                counters
            )

            combined_sections.append(
                f"### {index}. {sub_question}\n\n"
                f"{answer}"
            )

            combined_sources.extend(sources)
            combined_warnings.extend(warnings)

        except Exception as exc:

            combined_sections.append(
                f"### {index}. {sub_question}\n\n"
                f"Unable to retrieve an answer from "
                f"the {route.upper()} source."
            )

            combined_warnings.append(
                f"{route.upper()} execution failed "
                f"for '{sub_question}': {str(exc)}"
            )

    return {
        "answer": "\n\n---\n\n".join(combined_sections),
        "sources": combined_sources,
        "warnings": combined_warnings,
        "route": "hybrid"
    }
