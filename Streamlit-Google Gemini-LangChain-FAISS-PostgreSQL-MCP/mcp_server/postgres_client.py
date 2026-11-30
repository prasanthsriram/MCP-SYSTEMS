
import asyncio
import json
import os
import sys
import traceback

from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client
from mcp import StdioServerParameters


PROJECT_ROOT = Path(__file__).resolve().parent.parent

SERVER_FILE = (
    PROJECT_ROOT / "mcp_server" / "postgres_server.py"
)


async def _call_tool(tool_name, arguments=None):

    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        cwd=str(PROJECT_ROOT),
        env=os.environ.copy()
    )

    async with stdio_client(server_params) as (
        read_stream,
        write_stream
    ):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            # Discover available MCP tools
            available = await session.list_tools()

            allowed_tools = {
                tool.name for tool in available.tools
            }

            if tool_name not in allowed_tools:
                raise ValueError(
                    f"MCP tool not available: {tool_name}"
                )

            result = await session.call_tool(
                tool_name,
                arguments=arguments or {}
            )

            # if result.isError:
            #     raise RuntimeError(
            #         f"MCP tool execution failed: {tool_name}"
            #     )
            if result.isError:

                error_messages = []

                for item in result.content:
                    if getattr(item, "type", None) == "text":
                        error_messages.append(item.text)

                raise RuntimeError(
                    "\n".join(error_messages)
                    or f"MCP tool execution failed: {tool_name}"
                )

            # Prefer structured MCP results
            structured = getattr(
                result,
                "structuredContent",
                None
            )

            if structured is not None:
                return structured

            # Fallback to text content
            output = []

            for item in result.content:
                if getattr(item, "type", None) == "text":
                    output.append(item.text)

            text_result = "\n".join(output)

            try:
                return json.loads(text_result)
            except json.JSONDecodeError:
                return {"result": text_result}

def call_postgres_tool(tool_name, arguments=None):
    """
    Synchronous interface for Streamlit and qa_engine.
    Returns detailed errors for MCP debugging.
    """

    try:
        # Verify MCP server file exists
        if not SERVER_FILE.exists():
            raise FileNotFoundError(
                f"MCP server file not found: {SERVER_FILE}"
            )

        return asyncio.run(
            _call_tool(tool_name, arguments)
        )

    except Exception as error:

        detailed_error = "".join(
            traceback.format_exception(error)
        )

        # Print full exception in terminal
        print("\n========== MCP CLIENT ERROR ==========")
        print(detailed_error)
        print("======================================\n")

        return {
            "success": False,
            "error": detailed_error
        }
# def call_postgres_tool(tool_name, arguments=None):
#     """
#     Synchronous interface for Streamlit and qa_engine.
#     """

#     try:
#         return asyncio.run(
#             _call_tool(tool_name, arguments)
#         )

#     except Exception as error:
#         return {
#             "success": False,
#             "error": str(error)
#         }


def get_postgres_tools():
    """
    Return the available MCP tool names.
    """

    return call_postgres_tool_list()


def call_postgres_tool_list():

    try:
        async def _list():

            server_params = StdioServerParameters(
                command=sys.executable,
                args=[str(SERVER_FILE)],
                cwd=str(PROJECT_ROOT),
                env=os.environ.copy()
            )

            async with stdio_client(
                server_params
            ) as (read_stream, write_stream):

                async with ClientSession(
                    read_stream,
                    write_stream
                ) as session:

                    await session.initialize()

                    response = await session.list_tools()

                    return [
                        tool.name
                        for tool in response.tools
                    ]

        return asyncio.run(_list())

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }
