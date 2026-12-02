import os
import re
import sys

from pathlib import Path

import sqlglot
from sqlglot import exp

from dotenv import load_dotenv

from sqlalchemy import (
    create_engine,
    text,
    inspect
)

from sqlalchemy.engine import URL

from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("PostgreSQL Read Only Server")

# -------------------------------------------------
# Database configuration
# -------------------------------------------------
# Load .env from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")

DB_SCHEMA = os.getenv("POSTGRES_SCHEMA", "public")

MAX_ROWS = int(os.getenv("POSTGRES_MAX_ROWS", "500"))
QUERY_TIMEOUT = int(os.getenv("POSTGRES_QUERY_TIMEOUT", "10"))

if not all([DB_NAME, DB_USER, DB_PASSWORD]):
    raise RuntimeError(
        "PostgreSQL configuration is incomplete. "
        "Check POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD."
    )

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=2,
    max_overflow=0,
    connect_args={
        "options": f"-c statement_timeout={QUERY_TIMEOUT * 1000}"
    }
)

# DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
# DB_PORT = os.getenv("POSTGRES_PORT", "5432")
# DB_NAME = os.getenv("POSTGRES_DB")
# DB_USER = os.getenv("POSTGRES_USER")
# DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")

# DB_SCHEMA = os.getenv("POSTGRES_SCHEMA", "public")

# MAX_ROWS = int(os.getenv("POSTGRES_MAX_ROWS", "500"))
# QUERY_TIMEOUT = int(
#     os.getenv("POSTGRES_QUERY_TIMEOUT", "10")
# )

# if not all([DB_NAME, DB_USER, DB_PASSWORD]):
#     raise RuntimeError("PostgreSQL configuration is incomplete")

# DATABASE_URL = (
#     f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
#     f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
# )

# engine = create_engine(
#     DATABASE_URL,
#     pool_pre_ping=True,
#     pool_size=2,
#     max_overflow=0,
#     connect_args={
#         "options": f"-c statement_timeout={QUERY_TIMEOUT * 1000}"
#     }
# )

# -------------------------------------------------
# Helpers
# -------------------------------------------------
def get_allowed_tables():

    inspector = inspect(engine)

    existing_tables = set(
        inspector.get_table_names(schema=DB_SCHEMA)
    )

    configured_tables = {
        item.strip()
        for item in os.getenv(
            "POSTGRES_ALLOWED_TABLES", ""
        ).split(",")
        if item.strip()
    }

    if not configured_tables:
        return set()

    # Only tables explicitly approved in .env
    return existing_tables.intersection(
        configured_tables
    )
# def get_allowed_tables():
#     inspector = inspect(engine)

#     return set(
#         inspector.get_table_names(schema=DB_SCHEMA)
#     )

def validate_select_query(sql: str):

    if not sql or len(sql) > 10000:
        raise ValueError("Invalid SQL query")

    try:
        statements = sqlglot.parse(
            sql,
            read="postgres"
        )

        if len(statements) != 1 or statements[0] is None:
            raise ValueError("Only one SQL statement is permitted")

        query = statements[0]

        # Only SELECT queries are permitted.
        if not isinstance(query, exp.Select):
            raise ValueError("Only SELECT queries are permitted")

        # Reject modifying or administrative operations.
        forbidden_node_names = {
            "Insert", "Update", "Delete",
            "Drop", "Alter", "Create",
            "Command", "Merge", "Copy",
            "Grant", "Revoke"
        }
        for node in query.walk():
            if node.__class__.__name__ in forbidden_node_names:
                raise ValueError("Unsafe SQL operation detected")
        # forbidden_types = (
        #     exp.Insert,
        #     exp.Update,
        #     exp.Delete,
        #     exp.Drop,
        #     exp.Alter,
        #     exp.Create,
        #     exp.Command,
        #     exp.Merge,
        #     exp.Copy,
        #     exp.Grant,
        #     exp.Revoke,
        # )

        # for node in query.walk():
        #     if isinstance(node, forbidden_types):
        #         raise ValueError("Unsafe SQL operation detected")

        # Enforce permitted table names.
        allowed_tables = {
            item.strip()
            for item in os.getenv(
                "POSTGRES_ALLOWED_TABLES", ""
            ).split(",")
            if item.strip()
        }

        if not allowed_tables:
            raise ValueError("No database tables are allowlisted")

        referenced_tables = list(query.find_all(exp.Table))

        if not referenced_tables:
            raise ValueError("Query must reference an approved table")

        for table in referenced_tables:

            if table.name not in allowed_tables:
                raise ValueError(
                    f"Table not permitted: {table.name}"
                )

            if table.db and table.db != DB_SCHEMA:
                raise ValueError("Database schema not permitted")

        # Block sensitive PostgreSQL functions.
        blocked_functions = {
            "pg_read_file",
            "pg_read_binary_file",
            "pg_write_file",
            "pg_ls_dir",
            "pg_terminate_backend",
            "pg_cancel_backend",
        }

        for function in query.find_all(exp.Func):

            function_name = function.sql_name().lower()

            if function_name in blocked_functions:
                raise ValueError("Restricted SQL function")

        return query

    except sqlglot.errors.ParseError as error:
        raise ValueError("Invalid PostgreSQL SQL syntax") from error

# def validate_select_query(sql: str):
    """
    Basic SQL validation.

    The database role must also have SELECT-only
    privileges. This validation is not the security
    boundary by itself.
    """

    if not sql or not sql.strip():
        raise ValueError("SQL query cannot be empty")

    normalized = sql.strip()

    if len(normalized) > 10000:
        raise ValueError("SQL query is too long")

    # Allow a single SQL statement only.
    if ";" in normalized.rstrip(";"):
        raise ValueError("Multiple SQL statements are prohibited")

    # Reject comments to reduce ambiguity.
    if "--" in normalized or "/*" in normalized:
        raise ValueError("SQL comments are prohibited")

    # Reject common non-read operations.
    forbidden = re.compile(
        r"\b("
        r"INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|"
        r"CREATE|GRANT|REVOKE|COPY|CALL|DO|"
        r"EXECUTE|VACUUM|REFRESH|"
        r"PG_READ_FILE|PG_WRITE_FILE|"
        r"PG_TERMINATE_BACKEND|PG_CANCEL_BACKEND"
        r")\b",
        re.IGNORECASE
    )

    if forbidden.search(normalized):
        raise ValueError("Unsafe SQL operation detected")

    # Require a SELECT or WITH query.
    if not re.match(
        r"^\s*(SELECT|WITH)\b",
        normalized,
        re.IGNORECASE
    ):
        raise ValueError("Only SELECT queries are permitted")


# -------------------------------------------------
# MCP TOOL 1: List tables
# -------------------------------------------------

@mcp.tool()
def list_database_tables() -> dict:
    """
    List available tables in the permitted schema.
    """

    try:
        tables = sorted(get_allowed_tables())

        return {
            "success": True,
            "schema": DB_SCHEMA,
            "tables": tables
        }

    except Exception:
        return {
            "success": False,
            "error": "Unable to retrieve database tables"
        }


# -------------------------------------------------
# MCP TOOL 2: Describe table
# -------------------------------------------------

@mcp.tool()
def describe_table(table_name: str) -> dict:
    """
    Return column information for an approved table.
    """

    try:
        if table_name not in get_allowed_tables():
            return {
                "success": False,
                "error": "Table not permitted"
            }

        inspector = inspect(engine)

        columns = inspector.get_columns(
            table_name,
            schema=DB_SCHEMA
        )

        return {
            "success": True,
            "table": table_name,
            "columns": [
                {
                    "name": column["name"],
                    "type": str(column["type"]),
                    "nullable": column["nullable"]
                }
                for column in columns
            ]
        }

    except Exception:
        return {
            "success": False,
            "error": "Unable to describe table"
        }


# -------------------------------------------------
# MCP TOOL 3: Execute SELECT query
# -------------------------------------------------

@mcp.tool()
def execute_readonly_query(sql: str) -> dict:
    """
    Execute an approved read-only SELECT query.
    """

    try:

        parsed_query = validate_select_query(sql)

        # Normalize and limit query results.
        if not parsed_query.args.get("limit"):

            parsed_query = parsed_query.limit(
                MAX_ROWS + 1
            )

        safe_sql = parsed_query.sql(
            dialect="postgres"
        )

        with engine.connect() as connection:

            # Database-level read-only transaction
            connection.exec_driver_sql(
                "SET TRANSACTION READ ONLY"
            )

            result = connection.execute(
                text(safe_sql)
            )

            rows = [
                dict(row)
                for row in result.mappings().fetchmany(
                    MAX_ROWS + 1
                )
            ]

            truncated = len(rows) > MAX_ROWS
            rows = rows[:MAX_ROWS]

            return {
                "success": True,
                "row_count": len(rows),
                "truncated": truncated,
                "data": rows
            }

    except ValueError as error:

        return {
            "success": False,
            "error": str(error)
        }

    except Exception:

        return {
            "success": False,
            "error": "Database query failed"
        }
# def execute_readonly_query(sql: str) -> dict:
    """
    Execute a read-only SQL query.

    Only approved tables and SELECT statements
    are allowed.
    """

    try:
        validate_select_query(sql)

        # Restrict access to the configured schema.
        if not re.search(
            r"\b" + re.escape(DB_SCHEMA) + r"\.",
            sql,
            re.IGNORECASE
        ):
            # This is intentionally strict: use schema-qualified
            # table names in generated queries.
            return {
                "success": False,
                "error": (
                    f"Use schema-qualified tables: "
                    f"{DB_SCHEMA}.table_name"
                )
            }

        with engine.connect() as connection:

            # Enforce transaction read-only mode.
            connection.exec_driver_sql(
                "SET TRANSACTION READ ONLY"
            )

            result = connection.execute(text(sql))

            rows = [
                dict(row)
                for row in result.mappings().fetchmany(
                    MAX_ROWS + 1
                )
            ]

            truncated = len(rows) > MAX_ROWS
            rows = rows[:MAX_ROWS]

            return {
                "success": True,
                "row_count": len(rows),
                "truncated": truncated,
                "data": rows
            }

    except ValueError as error:
        return {
            "success": False,
            "error": str(error)
        }

    except Exception:
        return {
            "success": False,
            "error": "Database query failed"
        }


# -------------------------------------------------
# MCP TOOL 4: Database summary
# -------------------------------------------------
@mcp.tool()
def get_database_summary() -> dict:
    """
    Test PostgreSQL connectivity and retrieve
    database and approved table information.
    """

    try:
        # Step 1: Verify actual database connection
        with engine.connect() as connection:

            db_info = connection.execute(
                text("""
                    SELECT
                        current_database() AS database,
                        current_schema() AS current_schema,
                        current_user AS username
                """)
            ).mappings().one()

        # Step 2: Retrieve approved tables
        tables = sorted(get_allowed_tables())

        # Step 3: Return database summary
        return {
            "success": True,
            "database": db_info["database"],
            "schema": DB_SCHEMA,
            "current_schema": db_info["current_schema"],
            "username": db_info["username"],
            "table_count": len(tables),
            "tables": tables
        }

    except Exception as error:

        import traceback
        traceback.print_exc()

        return {
            "success": False,
            "error": (
                f"{type(error).__name__}: {str(error)}"
            )
        }
    
# @mcp.tool()
# def get_database_summary() -> dict:
#     """
#     Return database and table information.
#     """

#     try:
#         tables = sorted(get_allowed_tables())

#         return {
#             "success": True,
#             "database": DB_NAME,
#             "schema": DB_SCHEMA,
#             "table_count": len(tables),
#             "tables": tables
#         }

#     except Exception:
#         return {
#             "success": False,
#             "error": "Unable to retrieve database summary"
#         }


# -------------------------------------------------
# Start MCP server
# -------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
