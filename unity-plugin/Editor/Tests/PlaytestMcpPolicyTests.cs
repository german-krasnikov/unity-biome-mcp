// TDD: C02 — PlaytestMcpPolicy post-parse compile-time rejection for MCP DSL steps.
// "Zero handler calls on rejection" is proven via CommandRouter.LastCommandName staying
// unchanged — PlaytestMcpPolicy.Validate never touches CommandRouter.Process*/CommandRegistry
// .Execute, so a real dispatch would be the only thing able to move that field.
using System.Collections.Generic;
using System.Threading.Tasks;
using NUnit.Framework;
using UnityMCP.Playtest.Core;

namespace UnityMCP.Editor.Tests
{
    [TestFixture]
    public class PlaytestMcpPolicyTests : UnityMCP.Editor.Testing.UnityMcpTestBase
    {
        private static PlaytestStep McpStep(string cmd, string args = "{}") =>
            new PlaytestStep { Type = StepType.Mcp, Method = cmd, Args = args };

        [TestCase("execute_code")]
        [TestCase("source_patch_write")]
        [TestCase("sync_compilation")]
        [TestCase("await_compile")]
        [TestCase("smart_build")]
        [TestCase("run_tests")]
        [TestCase("run_playtest")]
        [TestCase("package")]
        [TestCase("build")]
        public void Validate_DenylistedCommand_ProducesCompileError(string cmd)
        {
            var before = CommandRouter.LastCommandName;

            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep(cmd) }, null, isEditModeRun: false);

            Assert.IsNotNull(errors, $"'{cmd}' must produce a compile error");
            Assert.IsTrue(errors.Exists(e => e.Contains(cmd)), $"error should name '{cmd}': {string.Join("; ", errors)}");
            Assert.AreEqual(before, CommandRouter.LastCommandName, "policy validation must never dispatch the denied command");
        }

        [Test]
        public void Validate_BatchCommand_Rejected()
        {
            var before = CommandRouter.LastCommandName;

            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("execute_batch", "{\"commands\":\"editor action=stop\"}") },
                null, isEditModeRun: false);

            Assert.IsNotNull(errors, "'batch' must be rejected — nested commands bypass step-level policy checks");
            Assert.IsTrue(errors.Exists(e => e.Contains("batch")));
            Assert.AreEqual(before, CommandRouter.LastCommandName, "policy validation must never dispatch the denied command");
        }

        [Test]
        public void Validate_EditorPlayRejected_EditorSelectAllowed()
        {
            var before = CommandRouter.LastCommandName;

            var playErrors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("editor", "{\"action\":\"play\"}") }, null, isEditModeRun: false);
            Assert.IsNotNull(playErrors, "editor(action=play) must be rejected");
            Assert.IsTrue(playErrors.Exists(e => e.Contains("editor")));

            var selectErrors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("editor", "{\"action\":\"select\"}") }, null, isEditModeRun: false);
            Assert.IsNull(selectErrors, "editor(action=select) must be allowed");

            Assert.AreEqual(before, CommandRouter.LastCommandName);
        }

        [TestCase("stop")]
        [TestCase("pause")]
        [TestCase("unpause")]
        public void Validate_EditorStopPause_Rejected(string action)
        {
            var before = CommandRouter.LastCommandName;

            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("editor", $"{{\"action\":\"{action}\"}}") }, null, isEditModeRun: false);

            Assert.IsNotNull(errors, $"editor(action={action}) must be rejected — it can stop/pause Play Mode mid-playtest");
            Assert.IsTrue(errors.Exists(e => e.Contains("editor")));
            Assert.AreEqual(before, CommandRouter.LastCommandName, "policy validation must never dispatch the denied command");
        }

        [Test]
        public void Validate_EditModeRuntimeCommandRejectedBeforeDispatch()
        {
            var before = CommandRouter.LastCommandName;

            // get_frame_stats is registered runtime:true (CommandRouter.Registration.cs) —
            // only usable while Play Mode is active.
            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("get_frame_stats") }, null, isEditModeRun: true);

            Assert.IsNotNull(errors, "a runtime-only command must be rejected in an Edit-mode playtest");
            Assert.IsTrue(errors.Exists(e => e.Contains("get_frame_stats")));
            Assert.AreEqual(before, CommandRouter.LastCommandName);

            // The same command is fine when the run targets Play Mode.
            var playModeErrors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("get_frame_stats") }, null, isEditModeRun: false);
            Assert.IsNull(playModeErrors);
        }

        [Test]
        public void Validate_RegisteredPluginCommandAllowedWithoutParserChange()
        {
            var snapshot = CommandRegistry.CaptureForTest();
            RegisterCleanup(() => CommandRegistry.RestoreForTest(snapshot));
            CommandRegistry.Register("test_mcp_policy_plugin_cmd", _ => "ok", required: "", optional: "");

            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("test_mcp_policy_plugin_cmd") }, null, isEditModeRun: true);

            Assert.IsNull(errors, "a registered command must be accepted without any PlaytestMcpPolicy source change");
        }

        [Test]
        public void Validate_AllowedCommand_NoError()
        {
            var errors = PlaytestMcpPolicy.Validate(
                new List<PlaytestStep> { McpStep("get_scene_tree", "{\"depth\":1}") }, null, isEditModeRun: true);

            Assert.IsNull(errors);
        }

        [TestCase("get_hierarchy", "get_scene_tree")]
        [TestCase("rename_object", "rename_node")]
        [TestCase("console_mark", "mark_console")]
        public async Task Run_RetiredCommandRejectedBeforeAndAfterExpansion(string retired, string canonical)
        {
            var before = CommandRouter.LastCommandName;
            var expected = $"retired command '{retired}'; use '{canonical}'";

            foreach (var script in new[] { $"MCP {retired}", $"VAL $tool {retired}\nMCP $tool" })
            {
                var parse = new TaskCompletionSource<string>();
                PlaytestRunner.Run(script, 5f, parse, requiresPlayMode: false);
                Assert.IsTrue(parse.Task.IsCompleted, "Literal and VAL commands must fail before dispatch");
                var rejection = await parse.Task;
                StringAssert.StartsWith("PARSE ERROR", rejection);
                StringAssert.Contains(expected, rejection);
            }
            Assert.AreEqual(LineStatus.Invalid, NlCommandWindow.GetLineStatus($"MCP {retired}"));

            // VAR reads a live scene property. Captures from MCP INTO are a different binding mechanism.
            var source = new UnityEngine.GameObject(retired);
            TrackOwnedObject(source);
            var runtime = new TaskCompletionSource<string>();
            PlaytestRunner.Run($"VAR $tool @/{source.name}|GameObject|name\nMCP $tool", 5f, runtime, requiresPlayMode: false);
            var completed = await Task.WhenAny(runtime.Task, Task.Delay(5000));
            Assert.AreSame(runtime.Task, completed, "The runtime VAR step must finish");
            var result = await runtime.Task;
            StringAssert.Contains("PLAYTEST: 0/1", result);
            StringAssert.Contains($"MCP {retired} — FAIL: {expected}", result);
            Assert.AreEqual(before, CommandRouter.LastCommandName, "Retired commands must never dispatch");
        }

        // ── Wiring proof: PlaytestRunner.Run() itself short-circuits before Tick() ever runs ──

        [Test]
        public async Task Run_ScriptWithDenylistedMcpStep_RejectedBeforeAnySideEffect()
        {
            var before = CommandRouter.LastCommandName;
            var tcs = new TaskCompletionSource<string>();

            PlaytestRunner.Run("MCP execute_code code=1\n", 5f, tcs, requiresPlayMode: false);

            Assert.IsTrue(tcs.Task.IsCompleted, "policy rejection must short-circuit before Tick()/EditorApplication.update");
            var result = await tcs.Task;

            StringAssert.StartsWith("PARSE ERROR", result);
            StringAssert.Contains("execute_code", result);
            Assert.AreEqual(before, CommandRouter.LastCommandName, "the denied command must never reach CommandRouter dispatch");
        }

        // ── Dispatch-time re-check must run the FULL policy, not just the hard denylist ──
        // (a VAR sigil resolves after Validate() already ran at parse time, so a step built
        // with an already-resolved "stop" action — exactly what VAR expansion produces at
        // runtime — is the faithful reproduction: it never goes through Validate at all.)

        [Test]
        public void ExecuteStep_EditorStopStepConstructedDirectly_DeniedAtDispatchTime()
        {
            var before = CommandRouter.LastCommandName;
            var step = new PlaytestStep { Type = StepType.Mcp, Method = "editor", Args = "{\"action\":\"stop\"}" };
            var results = new List<string>();
            int passed = 0, failed = 0;

            bool done = PlaytestRunner.ExecuteSyncStep(step, null, results, ref passed, ref failed, 0);

            Assert.IsTrue(done, "a denied MCP step must resolve synchronously — it must never reach the async CommandRouter dispatch");
            Assert.AreEqual(1, failed, string.Join("\n", results));
            Assert.IsTrue(results.Exists(r => r.Contains("Play Mode transitions")), string.Join("\n", results));
            Assert.AreEqual(before, CommandRouter.LastCommandName,
                "a step built directly with a resolved 'stop' action — as VAR expansion produces at runtime, " +
                "after parse-time Validate already ran — must never dispatch: the dispatch-time re-check must " +
                "run the full policy, not just the hard reload denylist");
        }
    }
}
