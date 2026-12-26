using System;
using System.Globalization;
using System.Linq;
using UnityEditor;

namespace UnityMCP.Editor
{
    /// <summary>
    /// The part of the console a playtest answers for: from its start on. An older error stays in the console (it even
    /// survives a domain reload), so a check without this limit would fail every later playtest.
    /// </summary>
    [InitializeOnLoad]
    internal static class PlaytestConsoleWindow
    {
        private const string PlayEntryKey = "MCP_PlaytestPlayEntry"; // SessionState: entering Play Mode reloads the domain

        // Phase 5.3 seam: the Playtest asmdef cannot reference ConsoleCapture. MCPServer wires it.
        internal static Func<DateTime, int, string> GetProblemsSince;

        // Outside a run: the whole log.
        internal static DateTime Start { get; private set; }

        private static bool _answersForEntry; // the window of this run begins at the entry into Play Mode

        static PlaytestConsoleWindow() => EditorApplication.playModeStateChanged += OnPlayModeChanged;

        internal static void OnPlayModeChanged(PlayModeStateChange change)
        {
            if (change == PlayModeStateChange.ExitingEditMode)
                SessionState.SetString(PlayEntryKey, DateTime.Now.Ticks.ToString(CultureInfo.InvariantCulture));
        }

        /// <summary>The first playtest of a Play Mode session with a console assert also answers for entering Play Mode: `fresh` and `auto_play`
        /// enter it for the playtest, and an error of Awake or Start comes before the first step.</summary>
        internal static void Open(DateTime runStart, bool requiresPlayMode)
        {
            Start = runStart;
            if (!requiresPlayMode) return;
            if (long.TryParse(SessionState.GetString(PlayEntryKey, ""), NumberStyles.None, CultureInfo.InvariantCulture, out var ticks)
                && ticks < runStart.Ticks)
            {
                Start = new DateTime(ticks);
                _answersForEntry = true;
            }
        }

        internal static void Close()
        {
            Start = default;
            _answersForEntry = false;
        }

        /// <summary>Problems for a console assert. Only an assert settles the entry into Play Mode: a playtest without one says
        /// nothing about it and leaves it to the next.</summary>
        internal static string Check(int count, string[] ignored = null)
        {
            if (_answersForEntry) SessionState.EraseString(PlayEntryKey);
            return Problems(count, ignored);
        }

        /// <summary>The last errors, exceptions and asserts of the window, one per line. "" if there are none.</summary>
        internal static string Problems(int count, string[] ignored = null)
        {
            var logs = GetProblemsSince?.Invoke(Start, count) ?? "";
            if (logs.Length == 0 || ignored == null || ignored.Length == 0) return logs;
            return string.Join("\n", logs.Split('\n')
                .Where(l => !ignored.Any(p => l.IndexOf(p, StringComparison.OrdinalIgnoreCase) >= 0))).Trim();
        }
    }
}
