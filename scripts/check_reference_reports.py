"""Check shared reference examples through the stdio MCP of a disposable Unity project.

Run with the server environment's Python and pass the project path and its
running editor's MCP port. For a batch-mode editor, set UNITY_MCP_ENABLE_BATCHMODE=1.
The check creates and deletes two temporary scene objects.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

from biome_editor.reference_examples import check_reference_example
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(project: Path, port: int) -> None:
    with tempfile.TemporaryDirectory(prefix="unity-reference-mcp-state-") as state:
        env = {
            **os.environ,
            "HOME": state,
            "UNITY_MCP_HOST": "127.0.0.1",
            "UNITY_MCP_PORT": str(port),
            "UNITY_MCP_PROJECT_DIR": str(project),
        }
        params = StdioServerParameters(
            command=sys.executable,
            args=["-c", "from unity_mcp.cli import main; main()"],
            cwd=project,
            env=env,
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as mcp:
            await mcp.initialize()
            tools = {tool.name: tool for tool in (await mcp.list_tools()).tools}
            assert "path" in tools["validate_references"].input_schema["required"]
            missing_path = await mcp.call_tool("validate_references", {})
            assert missing_path.is_error, missing_path

            async def call(name: str, /, **args):
                result = await mcp.call_tool(name, args)
                assert not result.is_error, (name, args, result)
                assert len(result.content) == 1 and result.content[0].type == "text", result
                return result.content[0].text

            actual_project = await call("editor", action="project_path")
            assert Path(actual_project).resolve() == project, actual_project

            prefix = f"BiomeReferenceFixture{uuid4().hex}"
            source = f"/{prefix}Source"
            target = f"/{prefix}Target"
            await call("create_object", name=source[1:], components="HingeJoint")
            try:
                await call("create_object", name=target[1:], components="Rigidbody")
                try:
                    await call(
                        "set_property",
                        path=source,
                        component="HingeJoint",
                        prop="m_ConnectedBody",
                        value=target,
                        ref_component_type="Rigidbody",
                    )
                    live = json.loads(await call("validate_references", path=source, depth=1, verbose=True))
                    check_reference_example("live_target", live)
                    assert "m_ConnectedBody" in live["details"], live
                    print("live_target:", live)
                finally:
                    await call("delete_object", path=target)

                deleted = json.loads(await call("validate_references", path=source, depth=1))
                check_reference_example("deleted_target", deleted)
                assert "m_ConnectedBody" in deleted["details"], deleted
                print("deleted_target:", deleted)
                whole_scene = json.loads(await call("validate_references", path="/", depth=1))
                assert source in whole_scene["details"], whole_scene
            finally:
                await call("delete_object", path=source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Disposable Unity project path")
    parser.add_argument("port", type=int, help="Running editor's MCP port")
    args = parser.parse_args()
    asyncio.run(check(args.project.resolve(), args.port))
