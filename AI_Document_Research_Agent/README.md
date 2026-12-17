# AI Document Research Agent

An AI-powered document research application built using **Retrieval-Augmented Generation (RAG), Google Gemini, FAISS, PostgreSQL MCP, and open-source reranking models**.

The application allows users to upload documents, ask natural-language questions, retrieve relevant information, and generate answers with source references.

It also supports structured database queries through MCP, sensitive information protection, prompt-injection detection, and Redis-based caching.

## 1. Key Features

- **Document Upload:** Supports PDF, DOCX, XLSX/XLSM, and TXT files.
- **Document Processing:** Extracts text, cleans content, and prepares metadata.
- **Text Chunking:** Splits documents into smaller chunks for efficient retrieval.
- **Vector Database:** Uses FAISS for semantic document search.
- **LLM Integration:** Uses Google Gemini for question answering and SQL generation.
- **BGE Reranking:** Uses `BAAI/bge-reranker-v2-m3` to improve retrieved document relevance.
- **Semantic Cache:** Uses Redis and Sentence Transformers to identify semantically similar questions.
- **Exact LLM Cache:** Uses Redis to cache compatible LLM requests.
- **Security:** Integrates Microsoft Presidio for PII detection and anonymization, along with prompt-injection detection.
- **PostgreSQL MCP:** Supports read-only database queries through MCP tools.
- **Hybrid Question Answering:** Combines document-based answers and PostgreSQL query results.
- **Source References:** Provides document and database references for generated answers.

## 2. System Architecture

```mermaid
flowchart TD
    A[User / Streamlit UI] --> B[Question Validation]
    B --> C[Prompt Injection Detection]
    C --> D[LLM Router]

    D -->|Document Question| E[RAG Pipeline]
    D -->|Database Question| F[PostgreSQL MCP]
    D -->|Combined Question| G[Hybrid Agent]

    E --> H[Document Retrieval]
    H --> I[FAISS Vector Database]
    I --> J[BGE Reranker]
    J --> K[Document Security Checks]
    K --> L[Semantic Cache Lookup]

    L -->|Cache Hit| M[Cached Answer]
    L -->|Cache Miss| N[Gemini LLM]

    N --> O[Answer Generation]
    O --> P[Output Security Scan]
    P --> Q[Source References]

    F --> R[SQL Generation]
    R --> S[Read-only SQL Validation]
    S --> T[PostgreSQL Database]
    T --> U[Query Results]
    U --> V[Gemini Explanation]
    V --> W[Database References]

    G --> E
    G --> F
    M --> X[Final Response]
    Q --> X
    W --> X
    V --> X

    N <--> Y[Redis Exact LLM Cache]
    L <--> Z[Redis Semantic Cache]

    X --> A
```

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Programming Language | Python |
| LLM | Google Gemini |
| LLM Framework | LangChain |
| Embeddings | Google Generative AI Embeddings |
| Vector Database | FAISS |
| Reranking | BAAI/bge-reranker-v2-m3 |
| Semantic Cache Embeddings | all-MiniLM-L6-v2 |
| Cache | Redis |
| PII Protection | Microsoft Presidio |
| Database | PostgreSQL |
| Database Integration | Model Context Protocol (MCP) |
| SQL Validation | Read-only SQL validation / SQLGlot |
| Environment Configuration | Python dotenv |

## 4. Project Folder Structure

```text
AI-Document-Research-Agent/
│
├── app.py
├── document_processor.py
├── vector_store.py
├── qa_engine.py
├── security.py
├── reranker.py
├── semantic_cache.py
├── cache_config.py
│
├── mcp_server/
│   ├── __init__.py
│   ├── llm_router.py
│   ├── hybrid_agent.py
│   ├── sql_agent.py
│   ├── postgres_client.py
│   └── postgres_server.py
│
├── uploaded_documents/
│
├── faiss_index/
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## 5. Prerequisites

Install the following before running the application:

- Python 3.11 or 3.12 recommended for broad ML-library compatibility.
- Google Gemini API key.
- PostgreSQL database.
- Redis server.
- Git.
- Windows PowerShell or a compatible terminal.

Python 3.13 may also work, but verify compatibility of PyTorch, FlagEmbedding, and other machine-learning dependencies in your environment.

## 6. Installation and Setup

### Step 1: Clone the Repository

```powershell
git clone https://github.com/YOUR_USERNAME/AI-Document-Research-Agent.git

cd AI-Document-Research-Agent
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.venv\Scripts\activate
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

### Step 3: Install Dependencies

Install the project dependencies:

```powershell
pip install -r requirements.txt
```

If these packages are not already included in your requirements file, install the additional components:

```powershell
pip install redis sentence-transformers FlagEmbedding
```

For Presidio:

```powershell
pip install presidio-analyzer presidio-anonymizer
```

For PostgreSQL connectivity:

```powershell
pip install psycopg2-binary
```

Install spaCy language support if required by your Presidio configuration:

```powershell
python -m spacy download en_core_web_sm
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root.

Add the following configuration and replace the placeholders with your actual credentials:

```env
# Google Gemini
GOOGLE_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite

# Google Embeddings
EMBEDDING_MODEL=gemini-embedding-001

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_TTL=3600

# Semantic Cache
SEMANTIC_CACHE_TTL=3600
SEMANTIC_SIMILARITY_THRESHOLD=0.93

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=YOUR_DATABASE_NAME
POSTGRES_USER=YOUR_DATABASE_USER
POSTGRES_PASSWORD=YOUR_DATABASE_PASSWORD
```

**Important:** Ensure the PostgreSQL environment variable names match those used in your `postgres_client.py`. The example above is a configuration template, not a replacement for your existing connection implementation.

Never commit your `.env` file or API keys to GitHub.

### Step 5: Configure Redis

Start your Redis server and verify that it is running:

```powershell
redis-cli ping
```

Expected response:

```text
PONG
```

The application uses Redis for:

1. Exact LLM response caching.
2. Semantic question caching.

The semantic cache uses Redis keys and Python cosine-similarity calculations. This implementation does not require Redis Search or the `FT.CREATE` command.

### Step 6: Configure PostgreSQL

Start PostgreSQL and verify the database connection.

Ensure that:

- The database exists.
- The configured user has the required read permissions.
- The required tables are available.
- The MCP server uses read-only query execution.
- SQL validation is performed before execution.

Update the database connection configuration in:

```text
mcp_server/postgres_client.py
```

Run the MCP server using the entry point configured in your project.

### Step 7: Download Machine Learning Models

The application downloads the required models when they are first initialized.

**BGE Reranker**

```text
BAAI/bge-reranker-v2-m3
```

This model reranks the documents retrieved from FAISS.

**Semantic Cache Embedding Model**

```text
sentence-transformers/all-MiniLM-L6-v2
```

This model generates local embeddings to compare the semantic similarity of user questions.

The first model download may take time and requires internet connectivity. The BGE reranker is relatively resource-intensive.

## 7. Application Workflow

### Document Processing and RAG

1. User uploads a PDF, DOCX, XLSX, or TXT document.
2. Document processor extracts the content.
3. Extracted content is cleaned and split into chunks.
4. Gemini embedding model generates vector embeddings.
5. FAISS stores the document vectors.
6. User submits a question.
7. FAISS retrieves relevant document chunks.
8. BGE reranker reorders the retrieved chunks.
9. Security checks inspect retrieved content.
10. Semantic cache checks for a similar question with matching document context.
11. Gemini generates an answer if no valid cache entry exists.
12. Output security checks run before returning the answer.
13. The application displays the answer and source references.

### PostgreSQL MCP Workflow

1. User submits a database-related question.
2. LLM router identifies the PostgreSQL route.
3. SQL agent retrieves database schema information through MCP.
4. Gemini generates a SQL query.
5. The MCP server validates the SQL query.
6. Only permitted read-only queries are executed.
7. PostgreSQL returns the query results.
8. Gemini converts the results into a natural-language explanation.
9. The application displays the result with database source information.

### Hybrid Workflow

When a question requires both uploaded documents and database information:

1. Hybrid agent decomposes the question into individual tasks.
2. Document-related tasks are sent to the RAG pipeline.
3. Database-related tasks are sent to the PostgreSQL MCP pipeline.
4. Both results are collected.
5. Answers and source references are combined.
6. The final response is displayed in Streamlit.

## 8. Caching Architecture

The project implements two different caching mechanisms.

| Cache | Purpose |
|---|---|
| Redis Exact LLM Cache | Reuses compatible LLM responses for identical model requests. |
| Redis Semantic Cache | Reuses RAG answers for sufficiently similar questions with matching document context. |

### Exact LLM Cache

Uses LangChain Redis cache integration.

Benefits:
- Reduces repeated LLM calls for identical requests.
- Reduces response latency for cache hits.
- Reduces repeated model processing.

### Semantic Cache

Uses `all-MiniLM-L6-v2` to generate question embeddings and cosine similarity to identify similar questions.

Configuration:

```env
SEMANTIC_CACHE_TTL=3600
SEMANTIC_SIMILARITY_THRESHOLD=0.93
```

The cache also checks important numeric tokens, such as years and financial-year identifiers, and requires matching retrieved document context.

**Note:** Semantic caching is intended for RAG answers. PostgreSQL queries should execute against the live database rather than reuse potentially stale query results.

## 9. Security Implementation

The application follows a layered security approach.

| Security Layer | Purpose |
|---|---|
| Question Validation | Validates incoming user questions. |
| Prompt Injection Detection | Identifies suspicious instructions. |
| Presidio | Detects and anonymizes sensitive information. |
| Retrieved Context Validation | Checks document content before using it in prompts. |
| SQL Validation | Restricts database operations to permitted read-only queries. |
| Output Security Scan | Checks generated answers before returning them. |
| Cache Validation | Prevents unsafe cache reuse across different document contexts. |

Security checks should run before a semantic cache hit can return an answer. Cached answers must not bypass applicable output validation.

## 10. Run the Application

Activate the virtual environment:

```powershell
.venv\Scripts\activate
```

Start the Streamlit application:

```powershell
streamlit run app.py
```

Open the application in your browser:

```text
http://localhost:8501
```

## 11. Example Questions

### Document-based Questions

```text
What are the financial highlights in the annual report?

What is the employee leave policy?

Compare the sales performance across different regions.

What is the company's net profit?
```

### PostgreSQL Questions

```text
How many calendar days were there in 2024?

How many weekends were there in 2024?

How many days were there in each quarter of 2026?

Which weekday was 15 August 2024?
```

### Hybrid Questions

```text
Summarize the financial highlights from the annual report
and tell me how many weekends were there in 2024.
```

## 12. Troubleshooting

| Issue | Possible Solution |
|---|---|
| Gemini API key missing | Verify `GOOGLE_API_KEY` in `.env`. |
| Redis connection failed | Start Redis and verify using `redis-cli ping`. |
| PostgreSQL connection failed | Check database credentials, port, and server status. |
| FAISS index not found | Upload and process documents before asking questions. |
| Embedding quota exceeded | Check Gemini API quota and usage limits. |
| BGE model loading is slow | Allow the initial model download and check available RAM. |
| Semantic cache miss | Check context fingerprint, numeric tokens, and similarity threshold. |
| MCP query failure | Check MCP server status, SQL validation, and database permissions. |

## 13. Future Enhancements

- Redis Search vector indexing for scalable semantic caching.
- Improved document-level access control.
- Additional open-source reranking models.
- Support for more document formats.
- Automated evaluation of RAG retrieval quality.
- Observability and performance monitoring.
- More MCP tools for enterprise data sources.

## 14. License

Add your preferred open-source license information here.

---

**Project:** AI Document Research Agent

**Core Objective:** Build a secure, intelligent document and database research assistant using RAG, LLMs, MCP, reranking, and caching.
