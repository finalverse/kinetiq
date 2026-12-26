"""Operator-launched stdio transport. No listener, paths or commands in tools."""

import argparse
import asyncio
import json
from pathlib import Path
from threading import Event

from .agent import JobError, Session
from .registry import registry


async def serve(session: Session):
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    server = Server("kinetiq")

    @server.list_tools()
    async def tools():
        return [types.Tool(name=t["id"], description=t["description"],
                           inputSchema=t["inputSchema"], outputSchema=t["outputSchema"])
                for t in registry()]

    @server.call_tool(validate_input=False)
    async def dispatch(name, arguments):
        # Session is the common strict validator. Keep private input out of errors.
        stop = Event()
        try:
            return await asyncio.to_thread(session.call, name, arguments, cancelled=stop.is_set)
        except asyncio.CancelledError:
            stop.set()
            raise
        except Exception as exc:
            error = (dict(code=exc.code, message=str(exc)) if isinstance(exc, JobError)
                     else dict(code="unavailable", message="Restart the operator session."))
            return types.CallToolResult(isError=True, structuredContent=error,
                                        content=[types.TextContent(type="text", text=json.dumps(error))])

    async with stdio_server() as (reader, writer):
        await server.run(reader, writer, server.create_initialization_options())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Fresh private session directory")
    parser.add_argument("--cache", type=Path, help="Read-only parent of models and prediction")
    parser.add_argument("--portrait", type=Path, help="Grant access to one local JPEG or PNG")
    parser.add_argument("--consent", action="store_true", help="Confirm consent for processing and local derived exports")
    args = parser.parse_args()
    try:
        import mcp  # noqa: F401
        session = Session(args.output, cache=args.cache, image=args.portrait, consent=args.consent)
    except ImportError:
        parser.error("Install the agent extra and image for portrait access.")
    except (JobError, ValueError, OSError) as exc:
        parser.error(str(exc))
    asyncio.run(serve(session))


if __name__ == "__main__":
    main()
