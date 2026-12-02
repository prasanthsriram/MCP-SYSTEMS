# BGE Reranking for AI Document Research Agent

This document describes how to add the open-source
**`BAAI/bge-reranker-v2-m3`** model to the AI Document Research Agent.

The reranker improves the relevance ordering of document chunks
retrieved by FAISS before those chunks are passed to Google Gemini for
answer generation.

> **Scope:** This documents the document RAG reranking workflow. It does
> not replace FAISS, Gemini embeddings, PostgreSQL MCP, the LLM router,
> or existing security controls.

------------------------------------------------------------------------

## 1. Why reranking?

The current RAG retrieval process uses vector similarity to retrieve
candidate document chunks. Vector search is efficient, but the
highest-ranked candidates may not always be the most useful passages for
a specific question.

A reranker adds a second retrieval stage:

1.  FAISS retrieves a larger set of candidate chunks.
2.  BGE reranker scores each question--chunk pair.
3.  Candidates are sorted by relevance score.
4.  Only the top-ranked chunks are used as context for Gemini.
5.  Gemini generates an answer using the selected context and existing
    source citations.

Reranking is intended to improve the quality of the context supplied to
the LLM. It does not guarantee that every generated answer will be
correct.

## 2. Architecture

``` mermaid
flowchart TD
    A["User Question"] --> B["LLM Router"]
    B -->|RAG route| C["FAISS Similarity Search"]
    C --> D["Retrieve Candidate Chunks"]
    D --> E["BGE Reranker v2-m3"]
    E --> F["Rank by Relevance Score"]
    F --> G["Select Top-N Chunks"]
    G --> H["Existing RAG Security and Prompt Logic"]
    H --> I["Google Gemini Answer Generation"]
    I --> J["Answer with Document Citations"]

    B -->|PostgreSQL route| K["PostgreSQL MCP Workflow"]
    B -->|Hybrid route| L["Hybrid Agent"]
```

  -----------------------------------------------------------------------
  Stage                   Component               Purpose
  ----------------------- ----------------------- -----------------------
  First-stage retrieval   FAISS                   Retrieve candidate
                                                  chunks efficiently

  Second-stage retrieval  BGE reranker            Reorder candidates by
                                                  question relevance

  Answer generation       Google Gemini           Generate a grounded
                                                  answer

  Citation rendering      Existing QA/UI logic    Display document source
                                                  references
  -----------------------------------------------------------------------

## 3. Model

**Model:** `BAAI/bge-reranker-v2-m3`

Model page: [Hugging Face model
card](https://huggingface.co/BAAI/bge-reranker-v2-m3)

The model is a cross-encoder reranker. It evaluates a query and passage
together and returns a relevance score. It is not an embedding model and
does not create or replace the vectors stored in FAISS.

Therefore, adding the reranker does not require rebuilding the existing
FAISS index, provided the original document embeddings and vector store
remain unchanged.

## 4. Installation

Activate the project's virtual environment on Windows:

``` powershell
cd D:\Streamlit-Gemini\AI-Document-Research-Agent
.venv\Scripts\activate
```

Install the FlagEmbedding package:

``` powershell
pip install -U FlagEmbedding
```

Add `FlagEmbedding` to the project's `requirements.txt` after confirming
the installed package version in your environment.

The model weights are downloaded the first time the reranker is loaded.
Ensure that the machine has enough disk space and internet access for
the initial download.

## 5. Project files

The reranking integration adds one module:

``` text
AI-Document-Research-Agent/
│
├── app.py
├── document_processor.py
├── vector_store.py
├── qa_engine.py
├── security.py
├── reranker.py              # BGE reranking module
│
├── mcp_server/
│   ├── llm_router.py
│   ├── hybrid_agent.py
│   ├── sql_agent.py
│   ├── postgres_client.py
│   └── postgres_server.py
│
├── requirements.txt
├── .env
└── README.md
```

The existing document processing, vector storage, question routing, MCP
server, and UI modules remain in place.


After confirming performance and memory usage, consider increasing the
candidate pool to 15 and the final context to 5 chunks.

  Setting          Meaning
  ---------------- ----------------------------------------------------
  FAISS `k`        Number of initial candidate chunks
  `top_n`          Number of reranked chunks passed downstream
  Reranker score   Relative relevance score for a query--passage pair

Reranker scores should be treated as ranking scores, not as calibrated
probabilities of correctness.


## 6. Run the application

Restart Streamlit after installing the package and adding the reranker:

``` powershell
streamlit run app.py
```

Test document questions such as:

-   What was the net profit in FY 2025-26?
-   Compare the operating profit for FY 2024-25 and FY 2025-26.
-   What are the financial highlights?
-   Summarize the annual report.

PostgreSQL-only questions should continue to use the existing PostgreSQL
MCP route. The BGE reranker is used in the document retrieval stage.



## 7. Benefits and limitations

### Benefits

-   Improves the ordering of retrieved passages.
-   Helps select more relevant context for Gemini.
-   Keeps the existing FAISS vector store.
-   Preserves source metadata when original documents are returned.
-   Can be integrated into the existing RAG pipeline without changing
    the PostgreSQL MCP workflow.

### Limitations

-   Adds inference latency after vector search.
-   Requires downloading and loading model weights.
-   Uses additional RAM and CPU/GPU resources.
-   Does not guarantee answer correctness.
-   Does not replace prompt-injection protection or source validation.

## End-to-end RAG workflow

``` text
User Question
    |
    v
LLM Router
    |
    v
RAG Route
    |
    v
FAISS Similarity Search
    |
    v
Retrieve Candidate Chunks
    |
    v
BAAI/bge-reranker-v2-m3
    |
    v
Select Top-N Relevant Chunks
    |
    v
Existing Security and Prompt Logic
    |
    v
Google Gemini
    |
    v
Generated Answer + Source Citations
```

------------------------------------------------------------------------

## Project objective

The BGE reranking enhancement improves the document retrieval stage of
the AI Document Research Agent by adding a second-stage
relevance-ranking model.

The overall system continues to combine:

-   RAG for unstructured documents.
-   PostgreSQL MCP for structured database records.
-   LLM routing for source selection.
-   Hybrid orchestration for multi-source questions.
-   Security controls and source references for traceability.

**FAISS retrieves candidates. BGE reranks them. Gemini generates the
answer.**
