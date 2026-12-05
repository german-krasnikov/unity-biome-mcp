using System;
using System.Collections.Generic;
using UnityMCP.Playtest.Core;

namespace UnityMCP.Editor
{
    /// <summary>
    /// C02 — Editor-side Biome command policy for MCP DSL steps. Post-parse, pre-execution
    /// compile-time validation: walks every StepType.Mcp step and rejects reload/recursive/
    /// mode-transition commands and Edit-mode-incompatible runtime commands BEFORE Run()
    /// opens its isolation group or ticks a single step. Reuses the existing CommandRegistry
    /// (IsRegistered/IsRuntime) as the single source of truth — no second registry, no
    /// ScenarioApiDescriptor. Unregistered commands are NOT rejected here — deferred to
    /// CommandRouter's own runtime error path (C03's ReportsFailNotCrash contract).
    /// </summary>
    internal static class PlaytestMcpPolicy
    {
        // Reload / recursive-test / mode-transition commands: allowing these from inside a
        // script would let a script trigger a domain reload, start a nested test run, or
        // rebuild the Player mid-DSL-execution. Hard denylist — independent of registration.
        // Source of truth: DENY lines of dsl/tools.biome (ToolUi.PlaytestDenied, generated).
        // batch is in the generated set too: nested commands are opaque to CheckStep — hard-deny
        // the wrapper itself rather than recursively parsing/validating its "commands" payload.
        // Each MCP step already dispatches through CommandRouter, which handles sequencing, so a
        // batch call inside a DSL script has no legitimate use and would otherwise let any denied
        // command (e.g. "editor action=stop") bypass this whole policy.
        // Phase 5.3 seams — injected by MCPServer static ctor so Playtest asmdef does not depend
        // on ToolUi (generated monolith type) or EditorArgs (generated monolith type).
        internal static HashSet<string> PlaytestDenied;
        internal static Func<string, string> GetEditorAction;
        private static HashSet<string> _hardDenylist => PlaytestDenied ?? new HashSet<string>();
        // Phase 5.3: injectable seam — decouples PlaytestMcpPolicy from CommandRegistry (monolith).
        // MCPServer() wires this to CommandRegistry.IsRuntime; tests can inject a stub.
        internal static Func<string, bool> IsRuntimeCommand;
        internal static Func<string, string> ResolveWireCommand;
        internal static Func<string, string> ResolvePublicCommand;

        internal static string RetiredCommandError(string command)
        {
            var publicName = ResolvePublicCommand?.Invoke(command) ?? command;
            return publicName == command ? null : $"retired command '{command}'; use '{publicName}'";
        }

        internal static bool HasRetiredCommand(IEnumerable<PlaytestStep> steps)
        {
            foreach (var step in steps)
                if (step.Type == StepType.Mcp && RetiredCommandError(step.Method) != null)
                    return true;
            return false;
        }

        internal static string WireCommand(string cmd) => ResolveWireCommand?.Invoke(cmd) ?? cmd;

        internal const string HardDenialReason =
            "denied — reload/recursive/mode-transition command not allowed inside a playtest";

        /// <summary>
        /// C04 — runtime defense-in-depth: the same hard denylist <see cref="Validate"/>
        /// enforces at compile time, exposed so ExecuteStep can re-check immediately before
        /// dispatch (belt and suspenders for a step that was constructed directly and never
        /// went through Validate/parsing).
        /// </summary>
        internal static bool IsHardDenied(string cmd) => _hardDenylist.Contains(WireCommand(cmd));

        /// <summary>
        /// Validates every MCP step in <paramref name="steps"/>. Appends one message per
        /// violation to <paramref name="errors"/> (creating the list on first violation).
        /// Returns the possibly-created list (same instance if no violation was found).
        /// </summary>
        internal static List<string> Validate(List<PlaytestStep> steps, List<string> errors, bool isEditModeRun)
        {
            foreach (var step in steps)
            {
                if (step.Type != StepType.Mcp) continue;
                var reason = CheckStep(step, isEditModeRun);
                if (reason == null) continue;
                errors ??= new List<string>();
                errors.Add($"MCP {step.Method}: {reason}");
            }
            return errors;
        }

        /// <summary>
        /// C04b — internal so the dispatch-time re-check (PlaytestRunner.Steps.cs) can reuse the
        /// exact same policy that Validate() runs at parse time. A VAR sigil (e.g. `editor
        /// action=$a`) resolves AFTER Validate() already ran, so checking only the hard denylist
        /// at dispatch time (the old IsHardDenied-only re-check) let a VAR-resolved value bypass
        /// the Play-Mode-transition and Edit-mode-runtime-command checks below.
        /// </summary>
        internal static string CheckStep(PlaytestStep step, bool isEditModeRun)
        {
            var retired = RetiredCommandError(step.Method);
            if (retired != null) return retired;
            var cmd = WireCommand(step.Method);
            if (_hardDenylist.Contains(cmd))
                return HardDenialReason;
            if (cmd == "editor")
            {
                var action = GetEditorAction?.Invoke(step.Args) ?? "";
                if (action == "play" || action == "stop" || action == "pause" || action == "unpause")
                    return "denied — Play Mode transitions are not allowed inside a playtest";
            }
            if (isEditModeRun && (IsRuntimeCommand?.Invoke(cmd) ?? false))
                return "requires Play Mode — not usable in an Edit-mode playtest";
            return null;
        }
    }
}
