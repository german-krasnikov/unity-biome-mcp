"""Measure fresh-process stdio startup and the first verified editor-bridge read.

Run with the installed server Python. Each pair alternates execution order.
Load workers run only during the loaded sample, and are stopped before continuing.
"""

import argparse
import asyncio
import json
import math
import os
import statistics
import subprocess
import sys
import time
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from gauntlet.fake_unity_peer import ScriptedUnityPeer
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


@contextmanager
def cpu_load(workers):
    """Start independent CPU-bound workers and wait until each is actually running."""
    children = []
    worker = "print('ready', flush=True)\nwhile True: sum(range(10_000))"
    try:
        for _ in range(workers):
            children.append(
                subprocess.Popen(
                    [sys.executable, "-I", "-S", "-c", worker],
                    stdout=subprocess.PIPE,
                )
            )
        for proc in children:
            if proc.stdout.readline() != b"ready\n":
                raise RuntimeError("CPU load worker failed to start")
        yield
    finally:
        for proc in children:
            proc.terminate()
        for proc in children:
            proc.wait()
            proc.stdout.close()


async def sample(executable, root, workers):
    peer = ScriptedUnityPeer(root)
    await peer.start()
    try:
        with cpu_load(workers):
            params = StdioServerParameters(
                command=str(executable),
                env={
                    "HOME": str(root),
                    "USERPROFILE": str(root),
                    "PATH": os.environ.get("PATH", ""),
                    "UNITY_MCP_TRANSPORT": "stdio",
                    "UNITY_MCP_PORT": str(peer.port),
                    "UNITY_MCP_PROJECT_PATH": str(root),
                    "UNITY_MCP_PROJECT_DIR": str(root),
                    "UNITY_MCP_IDLE_TIMEOUT": "0",
                },
            )
            start = time.perf_counter()
            async with (
                asyncio.timeout(90),
                stdio_client(params) as (read, write),
                ClientSession(read, write) as session,
            ):
                await session.initialize()
                init = time.perf_counter() - start
                result = await session.call_tool("get_hierarchy", {"depth": 1})
                total = time.perf_counter() - start
                assert not result.is_error and "Main Camera" in result.content[0].text
            return {
                "workers": workers,
                "initialize_s": init,
                "first_read_s": total,
                "after_initialize_s": total - init,
            }
    finally:
        await peer.close()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, default=20)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    parser.add_argument(
        "--executable", type=Path, default=Path(sys.executable).with_name("unity-biome-mcp")
    )
    args = parser.parse_args()
    if args.pairs < 1 or args.workers < 1:
        parser.error("pairs and workers must be positive")
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root / "Assets").mkdir()
        (root / "Library").mkdir()
        cache = root / ".unity-biome-mcp"
        cache.mkdir()
        (cache / "update_cache.json").write_text(
            json.dumps({"ts": time.time(), "latest": version("unity-biome-mcp")})
        )
        rows = []
        for pair in range(args.pairs):
            order = (0, args.workers) if pair % 2 == 0 else (args.workers, 0)
            for workers in order:
                row = await sample(args.executable, root, workers)
                rows.append(row)
                print(json.dumps({"pair": pair + 1, **row}), flush=True)
        for workers in (0, args.workers):
            summary = {}
            for metric in ("initialize_s", "after_initialize_s", "first_read_s"):
                values = sorted(row[metric] for row in rows if row["workers"] == workers)
                summary[metric] = {
                    "p50": statistics.median(values),
                    "p95": values[math.ceil(0.95 * len(values)) - 1],
                }
            print(
                json.dumps({"workers": workers, "pairs": args.pairs, "summary": summary}),
                flush=True,
            )


if __name__ == "__main__":
    asyncio.run(main())
