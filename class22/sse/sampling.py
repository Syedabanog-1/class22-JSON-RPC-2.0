import asyncio
import anthropic
from fastmcp import Client
from dotenv import load_dotenv
import os

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

async def main():
    try:
        # Connect to MCP server via SSE
        async with Client("http://localhost:8000/sse") as mcp_client:

            # Get tools from MCP server
            tools = await mcp_client.list_tools()

            # Convert MCP tools to Anthropic tool format
            anthropic_tools = [
                {
                    "name": tool.name,
                    "description": tool.description or "",
                    "input_schema": tool.inputSchema if tool.inputSchema else {"type": "object", "properties": {}}
                }
                for tool in tools
            ]

            print(f"Tools from MCP server: {[t['name'] for t in anthropic_tools]}\n")

            buggy_code = """
def add_numbers(a, b)
    return a + b
print(add_numbers(5, 3))
"""

            print("Agent is calling the LLM...\n")

            # Call Claude (Anthropic) with MCP tools
            client = anthropic.Anthropic()
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                tools=anthropic_tools,
                messages=[
                    {"role": "user", "content": f"Find the bug in this code:\n{buggy_code}"}
                ]
            )

            # If Claude wants to call an MCP tool, execute it
            for block in response.content:
                if block.type == "tool_use":
                    print(f"Claude is calling tool: {block.name}")
                    result = await mcp_client.call_tool(block.name, block.input)
                    print(f"Tool result: {result}\n")

                elif block.type == "text":
                    print("Bug Report:")
                    print(block.text)

    except ConnectionRefusedError:
        print("Error: Server is not running. Please start server.py first.")
    except KeyboardInterrupt:
        print("\nStopped by user.")
    except Exception as e:
        if "connection" in str(e).lower() or "closed" in str(e).lower():
            print("Server disconnected. Please restart the server.")
        else:
            raise


asyncio.run(main())
