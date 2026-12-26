// A playtest answers for the console from its start on, not for what was there before.
using System;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace UnityMCP.Editor.Tests
{
    [TestFixture]
    public class PlaytestConsoleWindowTests : UnityMCP.Editor.Testing.UnityMcpTestBase
    {
        [SetUp]
        public void SetUp()
        {
            var problems = PlaytestConsoleWindow.GetProblemsSince;
            PlaytestConsoleWindow.GetProblemsSince = ConsoleCapture.GetProblemsSince;
            Reset();
            RegisterCleanup(() =>
            {
                PlaytestConsoleWindow.GetProblemsSince = problems;
                Reset();
            });
        }

        private static void Reset()
        {
            ConsoleCapture.Clear();
            PlaytestConsoleWindow.Open(DateTime.Now, requiresPlayMode: true);
            PlaytestConsoleWindow.Check(1); // settles the entry into Play Mode
            PlaytestConsoleWindow.Close();
        }

        private static void LogAt(string message, DateTime time, LogType type = LogType.Error) =>
            ConsoleCapture.InjectForTestAt(message, type, time);

        [Test]
        public void ErrorBeforeTheRun_DoesNotCount()
        {
            var start = DateTime.Now;
            LogAt("old error", start.AddSeconds(-1));
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);

            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20));
        }

        [Test]
        public void ErrorBeforeTheRunKeptThroughADomainReload_DoesNotCount()
        {
            var start = DateTime.Now;
            LogAt("old error", start.AddMinutes(-50));
            ConsoleCapture.SimulateDomainReloadForTest();
            LogAt("a new log", start.AddSeconds(-1), LogType.Log);
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);

            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20));
        }

        [Test]
        public void LostErrorsBeforeTheRun_DoNotCount()
        {
            var start = DateTime.Now;
            for (int i = 0; i < 30; i++) LogAt($"old error {i}", start.AddSeconds(-1));
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);

            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20));
        }

        [TestCase(LogType.Error)]
        [TestCase(LogType.Exception)]
        [TestCase(LogType.Assert)]
        public void ProblemDuringTheRun_Counts(LogType type)
        {
            var start = DateTime.Now;
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);
            LogAt("new problem", start, type);

            StringAssert.Contains("new problem", PlaytestConsoleWindow.Problems(20));
        }

        [Test]
        public void ErrorDuringTheRun_CountsAfterADomainReload()
        {
            var start = DateTime.Now;
            LogAt("old error", start.AddSeconds(-1));
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);
            LogAt("new error", start.AddSeconds(1));
            ConsoleCapture.SimulateDomainReloadForTest();
            LogAt("a new log", start.AddSeconds(2), LogType.Log);

            var problems = PlaytestConsoleWindow.Problems(20);

            StringAssert.Contains("new error", problems);
            StringAssert.DoesNotContain("old error", problems);
        }

        [Test]
        public void ErrorWhileEnteringPlayMode_CountsForTheFirstPlaytestOnly()
        {
            LogAt("old error", DateTime.Now.AddSeconds(-1));
            PlaytestConsoleWindow.OnPlayModeChanged(PlayModeStateChange.ExitingEditMode);
            LogAt("error in Awake", DateTime.Now);
            ConsoleCapture.SimulateDomainReloadForTest();
            var start = DateTime.Now.AddSeconds(1);

            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);
            var first = PlaytestConsoleWindow.Check(20);
            PlaytestConsoleWindow.Close();
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);

            StringAssert.Contains("error in Awake", first);
            StringAssert.DoesNotContain("old error", first);
            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20));
        }

        [Test]
        public void ErrorWhileEnteringPlayMode_WaitsForAPlaytestThatAsserts()
        {
            PlaytestConsoleWindow.OnPlayModeChanged(PlayModeStateChange.ExitingEditMode);
            LogAt("error in Awake", DateTime.Now);
            var start = DateTime.Now.AddSeconds(1);

            PlaytestConsoleWindow.Open(start, requiresPlayMode: true); // a playtest without ASSERT_CONSOLE_CLEAN
            PlaytestConsoleWindow.Problems(3); // its failure snapshot
            PlaytestConsoleWindow.Close();
            PlaytestConsoleWindow.Open(start, requiresPlayMode: true);

            StringAssert.Contains("error in Awake", PlaytestConsoleWindow.Check(20));
        }

        [Test]
        public void EditModeRun_StartsWithTheRun()
        {
            PlaytestConsoleWindow.OnPlayModeChanged(PlayModeStateChange.ExitingEditMode);
            LogAt("old error", DateTime.Now);
            PlaytestConsoleWindow.Open(DateTime.Now.AddSeconds(1), requiresPlayMode: false);

            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20));
        }

        [Test]
        public void IgnoredText_DoesNotCount()
        {
            PlaytestConsoleWindow.Open(DateTime.Now.AddSeconds(-1), requiresPlayMode: true);
            LogAt("a known error", DateTime.Now);

            Assert.AreEqual("", PlaytestConsoleWindow.Problems(20, new[] { "KNOWN" }));
        }
    }
}
