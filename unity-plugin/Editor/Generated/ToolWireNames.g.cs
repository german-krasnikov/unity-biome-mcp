// Generated from dsl/tools.biome
// source-sha256=75c7b93d85eabd3e4a271d24824956aef2edb686212a94a61548368ae88b29ec
// Edit the source, then run biome generate.

namespace UnityMCP.Editor
{
    internal static class ToolWireNames
    {
        private static readonly (string Public, string Wire, bool Native)[] Renames =
        {
           ("execute_batch", "batch", true),
           ("mark_console", "console_mark", false),
           ("create_node", "create_object", true),
           ("delete_node", "delete_object", true),
           ("find_nodes", "find_objects", true),
           ("list_components", "get_components_list", true),
           ("get_console_logs", "get_console", true),
           ("get_console_logs_since", "get_console_since", false),
           ("get_scene_tree", "get_hierarchy", true),
           ("describe_node", "get_object_detail", true),
           ("rename_node", "rename_object", true),
           ("reparent_node", "set_parent", true),
           ("set_component_property", "set_property", true),
           ("sync_compilation", "sync_unity", false),
           ("undo", "undo_last", true),
        };

        internal static string Resolve(string command) => Legacy(command, nativeOnly: true);
        internal static string PreferenceKey(string command) => Legacy(command, nativeOnly: false);

        private static string Legacy(string command, bool nativeOnly)
        {
            foreach (var (publicName, wire, native) in Renames)
                if (publicName == command && (native || !nativeOnly)) return wire;
            return command;
        }

        internal static string Public(string command)
        {
            foreach (var (publicName, wire, _) in Renames)
                if (wire == command) return publicName;
            return command;
        }
    }
}
