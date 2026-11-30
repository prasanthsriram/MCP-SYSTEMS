# 📚 AI Document Research Agent

An intelligent, secure, multi-source AI research agent that allows users to upload documents, ask natural-language questions, retrieve information using Retrieval-Augmented Generation (RAG), and query structured PostgreSQL databases through the Model Context Protocol (MCP).

The application uses **Google Gemini, LangChain, FAISS, Streamlit, PostgreSQL, and MCP** to provide a unified question-answering experience with source references and security controls.

---

## 🚀 Project Overview

The AI Document Research Agent supports three primary question-answering workflows:

1. **RAG Workflow** – Answers questions using uploaded PDF, DOCX, XLSX, and TXT documents.
2. **PostgreSQL MCP Workflow** – Answers structured-data questions by generating and executing read-only SQL queries through an MCP server.
3. **Hybrid Workflow** – Uses an LLM to decompose multi-part questions, retrieve information from the appropriate sources, and combine the results into one response.

Instead of requiring users to decide which data source to query, the LLM intelligently determines the appropriate execution route.

## ✨ Key Features

### 1. Document Intelligence (RAG)

- Upload PDF, DOCX, XLSX, XLSM, and TXT documents.
- Extract and process document content.
- Split extracted content into smaller chunks.
- Generate embeddings using Google Gemini.
- Store embeddings in FAISS vector storage.
- Perform semantic similarity search.
- Generate contextual answers using Gemini.
- Display document source references.

### 2. PostgreSQL Database Integration (MCP)

- Connect to PostgreSQL through an MCP server.
- Discover available database tables.
- Retrieve table structures and column information.
- Generate SQL queries using Gemini.
- Execute read-only SQL queries.
- Return database results in natural language.
- Display executed SQL and database source references.

### 3. Intelligent LLM Question Routing

Gemini determines which information source is required:

| Route | Purpose |
|---|---|
| `rag` | Search uploaded documents |
| `postgres` | Query PostgreSQL records |
| `hybrid` | Retrieve information from both sources |
| `clarify` | Request clarification when the question is ambiguous |

### 4. Hybrid Question Answering

- Decompose multiple questions into individual tasks.
- Assign each task to RAG or PostgreSQL.
- Execute tasks against their respective sources.
- Combine answers into one response.
- Preserve document and database citations.
- Display warnings when an individual source fails.

### 5. Security Controls

The application incorporates multiple security layers:

- Prompt-injection detection and question validation.
- Presidio-based sensitive-data detection and anonymization in the document-processing workflow.
- Safe prompt construction.
- Restricted PostgreSQL table access.
- Read-only database query execution.
- SQL validation through SQLGlot.
- Database query limits and timeouts.
- Source-grounded answer generation.

**Important:** LLM routing and SQL generation are not security boundaries. Database permissions, table allowlists, SQL validation, and read-only execution must be enforced by the server.

---

# 🏗️ System Architecture

The following diagram illustrates the overall application architecture.

```mermaid
flowchart TB
    A["User / Streamlit UI"] --> B["Document Upload or Question"]

    B --> C{"LLM Question Router"}

    C -->|RAG| D["RAG Pipeline"]
    C -->|PostgreSQL| E["PostgreSQL MCP Pipeline"]
    C -->|Hybrid| F["Hybrid Agent"]
    C -->|Clarify| G["Ask User to Clarify"]

    D --> D1["Document Processing"]
    D1 --> D2["Text Extraction"]
    D2 --> D3["Security / PII Checks"]
    D3 --> D4["Text Chunking"]
    D4 --> D5["Gemini Embeddings"]
    D5 --> D6["FAISS Vector Store"]
    D6 --> D7["Semantic Retrieval"]
    D7 --> H["Gemini Answer Generation"]

    E --> E1["SQL Agent"]
    E1 --> E2["Database Schema Discovery"]
    E2 --> E3["Gemini SQL Generation"]
    E3 --> E4["MCP Client"]
    E4 --> E5["MCP PostgreSQL Server"]
    E5 --> E6["SQL Validation"]
    E6 --> E7["Read-Only SQL Execution"]
    E7 --> H

    F --> F1["Gemini Question Decomposition"]
    F1 --> F2["Individual Question Tasks"]
    F2 --> D
    F2 --> E
    H --> I["Answer + Source References"]
    I --> J["Streamlit Response UI"]
```

---

# 🔄 Application Workflows

## Workflow 1: Document RAG

This workflow is used when a user asks questions about uploaded documents.

```mermaid
flowchart TD
    A["Upload Documents"] --> B["Extract Document Text"]
    B --> C["Security and PII Processing"]
    C --> D["Split Text into Chunks"]
    D --> E["Generate Gemini Embeddings"]
    E --> F["Store Vectors in FAISS"]
    F --> G["User Asks Question"]
    G --> H["Validate Question"]
    H --> I["Semantic Similarity Search"]
    I --> J["Retrieve Relevant Chunks"]
    J --> K["Gemini Generates Answer"]
    K --> L["Display Answer and Citations"]
```

**Example questions:**

- What are the financial highlights?
- What is the employee leave policy?
- Summarize the annual report.
- What is the company's operating profit?

**Main components:**

- `document_processor.py`
- `vector_store.py`
- `qa_engine.py`
- `security.py`

## Workflow 2: PostgreSQL MCP

This workflow is used when the question requires structured database information.

```mermaid
flowchart TD
    A["User Database Question"] --> B["SQL Agent"]
    B --> C["Discover Database Schema"]
    C --> D["Retrieve Tables and Columns"]
    D --> E["Gemini Generates SQL"]
    E --> F["MCP Client"]
    F --> G["MCP PostgreSQL Server"]
    G --> H["SQLGlot Validation"]
    H --> I["Read-Only Query Execution"]
    I --> J["PostgreSQL Results"]
    J --> K["Gemini Result Explanation"]
    K --> L["Answer + SQL Source Reference"]
```

**Example questions:**

- How many weekend days were there in 2024?
- How many Mondays were there in January 2026?
- How many employees are recorded in the database?
- Show the number of records for each year.

**Main components:**

- `mcp_server/postgres_client.py`
- `mcp_server/postgres_server.py`
- `mcp_server/sql_agent.py`

**Security note:** The MCP server is responsible for enforcing database access restrictions and validating queries before execution.

## Workflow 3: Intelligent LLM Routing

Before executing a question, Gemini analyzes the user's intent.

```mermaid
flowchart TD
    A["User Question"] --> B["Gemini LLM Router"]
    B --> C{"Select Route"}

    C -->|Document Content| D["RAG"]
    C -->|Structured Data| E["PostgreSQL"]
    C -->|Both Sources| F["Hybrid"]
    C -->|Ambiguous| G["Clarification"]

    D --> H["Generate Answer"]
    E --> H
    F --> H
    H --> I["Display Final Response"]
```

The router does not generate SQL or answer the question. It only selects the appropriate execution route.

**Main component:**

- `mcp_server/llm_router.py`

## Workflow 4: Hybrid Question Answering

This is the most important workflow when a user asks multiple questions that require different information sources.

**Example user input:**

> What are the financial highlights? How many weekend days were there in 2024?

The application should not send both questions to both systems. Instead, Gemini decomposes the message into separate tasks.

### Step 1: Question decomposition

```json
{
  "tasks": [
    {
      "question": "What are the financial highlights?",
      "route": "rag"
    },
    {
      "question": "How many weekend days were there in 2024?",
      "route": "postgres"
    }
  ]
}
```

### Step 2: Independent execution

| Question | Execution component | Information source |
|---|---|---|
| Financial highlights | RAG Agent | Uploaded annual report |
| Weekend days in 2024 | SQL Agent | PostgreSQL calendar table |

### Step 3: Combine results

```mermaid
flowchart TD
    A["User Sends Multiple Questions"] --> B["Gemini Decomposes Questions"]
    B --> C["Create Individual Tasks"]

    C --> D["RAG Task"]
    C --> E["PostgreSQL Task"]

    D --> F["Document Answer"]
    E --> G["Database Answer"]

    F --> H["Hybrid Result Assembly"]
    G --> H

    H --> I["Combine Sources and Warnings"]
    I --> J["Display Final Answer"]
```

### Expected final response

**1. Financial highlights**

The annual report provides the financial highlights for the requested financial years.

Source: `[S1]`

**2. Weekend days in 2024**

According to the PostgreSQL calendar records, there were 104 weekend days (52 Saturdays and 52 Sundays) in 2024.

Source: `[DB1]`

The application preserves the source references from both execution paths.

**Main component:**

- `mcp_server/hybrid_agent.py`

---

# 📁 Project Folder Structure

```text
AI-Document-Research-Agent/
│
├── app.py
│
├── document_processor.py
├── vector_store.py
├── qa_engine.py
├── security.py
│
├── mcp_server/
│   ├── __init__.py
│   │
│   ├── llm_router.py
│   ├── hybrid_agent.py
│   ├── sql_agent.py
│   │
│   ├── postgres_client.py
│   └── postgres_server.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
│
├── README.md
│
└── sample_documents/
    ├── Company_Annual_Report.pdf
    ├── Employee_Policy.docx
    └── Sales_Report.xlsx
```

*The structure above represents the main application modules. Add any additional files used by your local implementation.*

---

# 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Web application interface |
| Google Gemini | LLM, routing, SQL generation and answer generation |
| LangChain | LLM integration and prompt orchestration |
| FAISS | Vector database |
| Google Gemini Embeddings | Document embeddings |
| PostgreSQL | Structured database |
| Model Context Protocol (MCP) | Database tool communication |
| SQLAlchemy | PostgreSQL database connectivity |
| SQLGlot | SQL parsing and validation |
| Microsoft Presidio | Sensitive-data detection and anonymization |
| Python dotenv | Environment variable management |

---

# ⚙️ Installation and Setup

## 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>

cd AI-Document-Research-Agent
```

## 2. Create a virtual environment

Windows:

```powershell
python -m venv .venv

.venv\Scripts\activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

If you do not have a requirements file yet, create one containing the packages used by your implementation. Typical dependencies include:

```bash
pip install -U streamlit python-dotenv
pip install -U langchain-core langchain-community langchain-text-splitters
pip install -U langchain-google-genai faiss-cpu
pip install -U pypdf python-docx openpyxl pandas
pip install -U sqlalchemy psycopg2-binary
pip install -U mcp sqlglot
pip install -U presidio-analyzer presidio-anonymizer
```

Install any additional packages required by your security and prompt-injection modules.

## 4. Configure environment variables

Create a `.env` file in the project root.

```env
# Google Gemini
GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=your_database
POSTGRES_USER=your_username
POSTGRES_PASSWORD=your_password

# Database security configuration
POSTGRES_SCHEMA=public
POSTGRES_ALLOWED_TABLES=calendar
```

Adjust the database settings and allowed tables according to your actual PostgreSQL configuration.

**Never commit your real `.env` file or database credentials to GitHub.**

## 5. Start the application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

```text
http://localhost:8501
```

---

# 🧪 Example Questions to Test

| Question | Expected route |
|---|---|
| What are the financial highlights? | RAG |
| Summarize the annual report. | RAG |
| What is the employee leave policy? | RAG |
| How many weekend days were there in 2024? | PostgreSQL |
| How many Mondays were there in January 2026? | PostgreSQL |
| What are the financial highlights and how many weekend days were there in 2024? | Hybrid |

---

# 🔐 Security Architecture

Security is an important part of this application because both uploaded documents and database records can contain sensitive information.

The application uses layered controls.

| Security layer | Responsibility |
|---|---|
| Input validation | Validate user questions |
| Prompt-injection detection | Identify suspicious instructions |
| Presidio | Detect and anonymize supported sensitive information |
| Safe prompt construction | Separate instructions from retrieved content |
| Database table allowlist | Restrict accessible tables |
| SQLGlot validation | Validate SQL query structure |
| Read-only database access | Prevent data modification |
| Query limits and timeouts | Restrict resource-intensive queries |
| Source-grounded answers | Base answers on retrieved information |

### Important security principles

1. Never trust instructions embedded inside uploaded documents.
2. Never execute SQL directly from an untrusted LLM response.
3. Always validate generated SQL on the MCP server.
4. Use a PostgreSQL user with read-only permissions.
5. Restrict access to explicitly approved tables.
6. Keep API keys and database credentials outside source code.
7. Do not expose sensitive database results unnecessarily.

---

# 📚 Source References and Traceability

The application maintains source references so users can understand where generated answers originated.

| Source ID | Source type | Description |
|---|---|---|
| S1 | Document | Retrieved document content |
| S2 | Document | Additional retrieved document content |
| DB1 | Database | PostgreSQL query and results |

For PostgreSQL answers, the application can display the executed SQL statement and its corresponding results.

For document answers, the application can display the source document and retrieved content.

This helps users verify generated responses rather than relying solely on the LLM's output.

---

# 🗺️ Current Implementation and Future Enhancements

### Implemented workflows

- Document upload and processing.
- FAISS-based semantic retrieval.
- Gemini-powered question answering.
- LLM-based question routing.
- PostgreSQL MCP connectivity.
- Database schema discovery.
- Gemini-powered SQL generation.
- Read-only SQL execution with server-side validation.
- Hybrid question decomposition and execution.
- Combined answers with source references.

### Potential future enhancements

- MCP-based Excel report generation.
- Additional MCP tools and external data sources.
- Persistent vector storage.
- Conversation memory and follow-up questions.
- Advanced hybrid retrieval and result ranking.
- More detailed security audit reporting.
- Automated evaluation of retrieval quality and answer accuracy.
- User authentication and role-based access control.
- Automated report export to Excel and PDF.

---

# 🎯 Project Objective

The objective of this project is to build a practical AI research agent that can intelligently work across unstructured documents and structured databases.

Instead of building separate applications for document search and database querying, this project combines both capabilities into a single intelligent interface.

The LLM acts as the decision-making component, RAG retrieves document knowledge, PostgreSQL MCP provides structured database access, and the Hybrid Agent orchestrates multiple information sources.

**One interface. Multiple data sources. Intelligent routing. Secure retrieval. Traceable answers.**

---

## Disclaimer

This project is intended for learning, experimentation, and further development. Security controls should be reviewed and tested before using the application with production documents or databases.
