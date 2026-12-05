// Generated from dsl/tools.biome
// source-sha256=9b7d54ea571406853b2abb51f21d7271956bf66a8beeaba7c994aaab4b0d1f7c
// Edit the source, then run biome generate.

namespace UnityMCP.Editor
{
    internal static partial class ToolUi
    {
        internal static string NextAfter(string cmd)
        {
            switch (cmd)
            {
                case "batch": return "get_console_logs level=Error";
                case "create_object": return "get_scene_tree depth=1";
                case "delete_object": return "get_scene_tree depth=1";
                case "manage_component": return "list_components";
                case "set_parent": return "get_scene_tree depth=1";
                case "set_property": return "get_console_logs level=Error";
                case "unwire_event": return "get_component";
                case "wire_event": return "validate_references";
                default:
                    return null;
            }
        }
    }
}
