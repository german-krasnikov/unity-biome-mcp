// Generated from dsl/tools.biome
// source-sha256=9b7d54ea571406853b2abb51f21d7271956bf66a8beeaba7c994aaab4b0d1f7c
// Edit the source, then run biome generate.

using System;
using System.Collections.Generic;

namespace UnityMCP.Editor
{
    internal static partial class ToolUi
    {
        internal static readonly HashSet<string> PlaytestDenied = new HashSet<string>(StringComparer.Ordinal)
        {
        "await_compile",
        "batch",
        "build",
        "execute_code",
        "package",
        "run_playtest",
        "run_tests",
        "smart_build",
        "source_patch_write",
        "sync_compilation",
        };
    }
}
