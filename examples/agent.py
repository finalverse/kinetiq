"""Run a real local MCP client, validating each selected step on the server."""
import asyncio
import json
from pathlib import Path
import sys

from kinetiq import profile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(folder):
    server = StdioServerParameters(command=sys.executable,
        args=["-m", "kinetiq.mcp_server", "--output", str(folder)])
    async with stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        names = [t.name for t in (await client.list_tools()).tools]
        print("Discovered", names)

        async def step(name, args):
            result = await client.call_tool(name, args)
            if result.isError:
                raise RuntimeError(result.content[0].text)
            return result.structuredContent

        project = json.loads(Path(__file__).with_name("blend.json").read_text("utf8"))
        assert project["variant"] in (await step("models", {}))["variants"]
        invalid = await client.call_tool("export", {"path": "forbidden"})
        assert invalid.isError
        ref = {"mesh": (await step("generate", project))["mesh"]}
        print(await step("validate", ref))
        print(await step("visualize", ref))
        print(await step("export", dict(ref, format="glb")))
        if "perform" in names:
            result = await step("perform", dict(profile=profile(), phase=.5))
            assert result["state"]["validation"]["status"] == "pass"
            assert (await step("validate", {"mesh": result["mesh"]}))["tiny_triangles"] == 0
            print(result["state"]["validation"])
        if "sequence" in names:
            from kinetiq.embodied import choreography
            cues = choreography("wave, present, nod, listen")
            result = await step("sequence", dict(profile=profile(), cues=cues, phase=.5))
            assert result["state"]["pose"]["action"] == "present"
            print("Sequence", result["state"]["pose"])


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1] if len(sys.argv) > 1 else "agent-review").resolve()))
