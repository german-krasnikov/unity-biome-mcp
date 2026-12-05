// In-session + persistent (EditorPrefs) tool approval cache.
// CLI assembly — no UIElements deps.
using System;
using System.Collections.Generic;
using UnityEditor;

namespace UnityMCP.Editor.Chat
{
    internal sealed class SessionAllowlist
    {
        private readonly HashSet<string> _session = new HashSet<string>();
        private const string Prefix = "MCPChat.AlwaysAllow.";

        private static string ToolKey(string name)
        {
            if (string.IsNullOrEmpty(name)) return name;
            var prefix = PermissionConfig.MCP_TOOL_PREFIX;
            return name.StartsWith(prefix, StringComparison.Ordinal)
                ? prefix + ToolWireNames.PreferenceKey(name.Substring(prefix.Length))
                : ToolWireNames.PreferenceKey(name);
        }

        public bool IsAutoApproved(string toolName)
            => _session.Contains(ToolKey(toolName)) || IsAlwaysAllowed(toolName);

        public void AddSession(string toolName) => _session.Add(ToolKey(toolName));

        public void AddAlways(string toolName)
        {
            _session.Add(ToolKey(toolName));
            EditorPrefs.SetBool(Prefix + ToolKey(toolName), true);
        }

        public bool IsAlwaysAllowed(string toolName)
            => EditorPrefs.GetBool(Prefix + ToolKey(toolName), false);

        public void RemoveAlways(string toolName)
            => EditorPrefs.DeleteKey(Prefix + ToolKey(toolName));

        public void ClearSession() => _session.Clear();
    }
}
