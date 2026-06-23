import asyncio
from typing import Optional
from contextlib import AsyncExitStack

from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


class MCPClient:
    def __init__(self):
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self._genai_client = None
    @property
    def genai_client(self):
        if self._genai_client is None:
            self._genai_client = genai.Client()
        return self._genai_client
    
    async def connect_to_server(self, server_script_path: str):
        """Connect to an MCP server

        Args:
            server_script_path: Path to the server script (.py or .js)
        """
        is_python = server_script_path.endswith('.py')
        is_js = server_script_path.endswith('.js')
        if not (is_python or is_js):
            raise ValueError("Server script must be a .py or .js file")

        if is_python:
            path = Path(server_script_path).resolve()
            server_params = StdioServerParameters(
                command="uv",
                args=["--directory", str(path.parent), "run", path.name],
                env=None,
            )
        else:
            server_params = StdioServerParameters(command="node", args=[server_script_path], env=None)

        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        self.stdio, self.write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))

        await self.session.initialize()

        response = await self.session.list_tools()
        tools = response.tools
        print("\nConnected to server with tools:", [tool.name for tool in tools])

    async def process_query(self, query: str) -> str:
        """Process a query using Claude and available tools"""

        messages = [{"role": "user", "parts": [{"text": query}]}]

        response = await self.session.list_tools()
        available_tools = [
            types.Tool(function_declarations=[
                types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters=tool.inputSchema 
                )
            ])
            for tool in response.tools
        ]

        response = self.genai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=messages,  
            config=types.GenerateContentConfig(
                tools=available_tools
            )
        )

        final_text = []

        assistant_message_content = []
        for part in response.candidates[0].content.parts:
            if part.text:
                final_text.append(part.text)
            elif part.function_call:
                tool_name = part.function_call.name
                tool_args = dict(part.function_call.args)

                result = await self.session.call_tool(tool_name, tool_args)
                final_text.append(f"[Calling tool {tool_name} with args {tool_args}]")

                # Build follow-up with tool result
                messages.append({
                    "role": "model",  
                    "parts": [{"function_call": {"name": tool_name, "args": tool_args}}]
                })

                messages.append({
                    "role": "user",
                    "parts": [{"function_response": {
                        "name": tool_name,
                        "response": {"result": str(result.content)}
                    }}]
                })

                response = self.genai_client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=messages,
                    config=types.GenerateContentConfig(tools=available_tools)
                )
                final_text.append(response.candidates[0].content.parts[0].text)

        return "\n".join(final_text)
    
    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("\nMCP Client Started!")
        print("Type your queries or 'quit' to exit.")

        while True:
            try:
                query = input("\nQuery: ").strip()

                if query.lower() == 'quit':
                    break

                response = await self.process_query(query)
                print("\n" + response)

            except Exception as e:
                print(f"\nError: {str(e)}")

    async def cleanup(self):
        """Clean up resources"""
        await self.exit_stack.aclose()  

async def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <path_to_server_script>")
        sys.exit(1)

    client = MCPClient()
    try:
        await client.connect_to_server(sys.argv[1])
        await client.chat_loop()
    finally:
        await client.cleanup()

if __name__ == "__main__":
    import sys
    asyncio.run(main())
