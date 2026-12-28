# SPDX-License-Identifier: MIT
"""Tests for skills/retro/scripts/session-scan.py. All data is synthetic.

Run from the repository root: python -m unittest discover -s tests
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "retro" / "scripts" / "session-scan.py"
TS = "2026-01-15T10:00:00.000Z"


def user(text, **extra):
    return {"type": "user", "timestamp": TS, "message": {"role": "user", "content": text}, **extra}


def typed(text, **extra):
    return user(text, origin={"kind": "human"}, **extra)


def queued(text, kind="human", **extra):
    return {"type": "attachment", "timestamp": TS,
            "attachment": {"type": "queued_command", "prompt": text, "origin": {"kind": kind}, **extra}}


def prompt(decision="accept", source="user_temporary"):
    return user([{"type": "tool_result", "tool_use_id": "t", "content": "ok"}],
                permissionDecision={"decision": decision, "source": source})


class SessionScan(unittest.TestCase):
    def scan(self, main, subagents=None, *args):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s1.jsonl"
            self.write(path, main)
            for name, recs in (subagents or {}).items():
                sub = Path(tmp) / "s1" / "subagents" / name
                sub.parent.mkdir(parents=True, exist_ok=True)
                self.write(sub, recs)
            run = subprocess.run([sys.executable, str(SCRIPT), "--transcript", str(path), *args],
                                 capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    @staticmethod
    def write(path, recs):
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")

    def quotes(self, report):
        return [c["quote"] for c in report["corrections"]]

    # Fault 1: a capped list looked complete.
    def test_a_capped_list_reports_its_true_total(self):
        r = self.scan([typed("Build it")] + [prompt() for _ in range(40)])
        self.assertEqual(len(r["permission_prompts"]), 25)
        self.assertEqual(r["totals"]["permission_prompts"]["main"], 40)
        self.assertIn("permission_prompts", r["truncated"])

    def test_a_capped_subagent_list_is_reported_too(self):
        r = self.scan([typed("Build it")], {"agent-a.jsonl": [prompt() for _ in range(30)]})
        self.assertIn("permission_prompts", r["truncated"])

    def test_nothing_is_called_truncated_when_everything_is_listed(self):
        r = self.scan([typed("Build it")] + [prompt() for _ in range(25)])
        self.assertEqual(r["truncated"], [])
        self.assertEqual(len(r["permission_prompts"]), 25)

    # Fault 2: subagents were left out of the prompt count.
    def test_subagent_prompts_and_denials_are_counted(self):
        r = self.scan([typed("Build it"), prompt(), prompt(source="config")], {
            "agent-a.jsonl": [prompt(), prompt()],
            "nested/agent-b.jsonl": [prompt(), prompt(decision="reject", source="hook")],
        })
        self.assertEqual(r["totals"]["permission_prompts"], {"main": 1, "subagents": 3, "total": 4})
        self.assertEqual(r["totals"]["permission_denials"]["total"], 1)
        self.assertEqual(sum(len(s["permission_prompts"]) for s in r["subagents"]), 3)

    # Fault 3: runtime text was quoted as the user's.
    def test_runtime_text_is_never_quoted_as_the_user(self):
        bad = "No, that is wrong. Always stop."
        r = self.scan([
            typed("Build it"),
            user(bad, origin={"kind": "task-notification"}),
            user(bad, origin={"kind": "peer"}, isMeta=True),
            user(bad, isMeta=True),
            user(bad, isCompactSummary=True),
            user("This session is being continued from a previous conversation. " + bad),
            user("Another Claude session sent a message: " + bad),
            user("Task (from the session that started this one): " + bad),
            user(f"<local-command-caveat>{bad}</local-command-caveat>"),
            user(f'<system-reminder id="x">{bad}</system-reminder id="x">'),
            queued(bad, kind="task-notification"),
            queued(bad, kind="peer", isMeta=True),
        ])
        self.assertEqual(r["corrections"], [])
        self.assertEqual(r["standing_instructions"], [])
        self.assertEqual(r["session"]["user_turns"], 1)

    def test_an_unknown_notice_is_not_the_user_where_the_version_marks_origin(self):
        notice = user("<new-kind-of-notice>No, wrong</new-kind-of-notice>", version="2")
        r = self.scan([typed("Build it", version="2"), notice, user("Actually, stop", version="1"),
                       user("<command-name>/plan</command-name><command-args>use pnpm instead</command-args>", version="2"),
                       user("[Request interrupted by user]", version="2")])
        self.assertEqual(self.quotes(r), ["Actually, stop", "use pnpm instead"])
        self.assertEqual(r["session"]["interrupts"], 1)

    def test_pasted_and_quoted_text_is_not_quoted_as_the_user(self):
        r = self.scan([
            typed("Build it"),
            typed('Read this <pasted_content id="1">No, that is wrong</pasted_content id="1">'),
            typed("<!-- reply 1 -->\n> I should have stopped\n\nGood plan"),
            typed("<!-- reply 1 -->\n> Done\n\nNo, use pnpm"),
        ])
        self.assertEqual(self.quotes(r), ["No, use pnpm"])
        self.assertEqual(r["session"]["user_turns"], 4)

    def test_each_injected_block_is_stripped_and_words_beside_it_are_kept(self):
        for tag in ("bash-input", "bash-stdout", "bash-stderr", "ide_selection", "ide_opened_file",
                    "teammate-message", "user-prompt-submit-hook"):
            block = f'<{tag} a="b">No, that is wrong. Always stop.</{tag}>'
            with self.subTest(tag=tag, case="block alone"):
                r = self.scan([typed("Build it"), user(block), typed(block)])
                self.assertEqual(r["corrections"] + r["standing_instructions"], [])
                self.assertEqual(r["session"]["user_turns"], 1)
            with self.subTest(tag=tag, case="beside a message"):
                r = self.scan([typed("Build it"), typed(block + "\nUse pnpm instead")])
                self.assertEqual(self.quotes(r), ["Use pnpm instead"])
                self.assertEqual(r["standing_instructions"], [])

    def assert_not_quoted(self, text):
        for make in (user, typed):  # a version that does not mark who wrote a message, and one that does
            r = self.scan([make("Build it"), make(text), make("No, use pnpm")])
            self.assertEqual(self.quotes(r), ["No, use pnpm"], text)
            self.assertEqual(r["standing_instructions"], [], text)
            self.assertEqual(r["session"]["unquoted_messages"], 1, text)

    def test_command_args_inside_a_block_are_not_quoted(self):
        args = "<command-args>No, wrong. Always stop.</command-args>"
        for tag in ("bash-stdout", "ide_selection", "teammate-message"):
            with self.subTest(tag=tag):
                r = self.scan([user("Build it"), user(f"<{tag}>{args}</{tag}>"),
                               user(f"<{tag}><command-name>/x</command-name>{args}</{tag}>\nLooks good")])
                self.assertEqual(r["corrections"] + r["standing_instructions"], [])
                self.assertEqual(r["session"]["user_turns"], 2)
        self.assert_not_quoted("The log says " + args)

    def test_a_literal_tag_inside_a_block_does_not_let_text_out(self):
        bad = "No, wrong. Always stop."
        for text in (
            f"<bash-stdout>x</bash-stdout> {bad}</bash-stdout>",
            f"<bash-stdout>x</bash-stdout> {bad} <bash-stdout>y</bash-stdout>",
            f"<bash-stdout><bash-stdout>x</bash-stdout> {bad}</bash-stdout>",
            f"<bash-stdout>x <bash-stdout>y</bash-stdout> {bad}",
            f"<bash-stdout>x</bash-stdout> {bad} <bash-stderr></bash-stdout><bash-stderr>y</bash-stderr></bash-stderr>",
            f"<bash-stdout>x</bash-stdout><command-name>/x</command-name><command-args>{bad}</command-args></bash-stdout>",
            # an unfinished tag right before the real closing tag
            f"<bash-stdout>x</bash-stdout> {bad} <bash-stdout </bash-stdout>",
            f"<bash-stdout>x</bash-stdout> {bad} <bash-stderr </bash-stdout><bash-stderr>y</bash-stderr>",
            f"<bash-stdout>x</bash-stdout> {bad} <command-args </bash-stdout>",
            # a made-up id on tags in two blocks whose content one command controls
            f'<bash-stdout>x</bash-stdout> {bad} <ide_selection id="1"></bash-stdout>'
            '<bash-stderr></ide_selection id="1"><bash-stderr>y</bash-stderr>',
            f'<bash-stdout>x</bash-stdout> {bad} <pasted_content id="1"></bash-stdout>'
            '<bash-stderr></pasted_content id="1"><bash-stderr>y</bash-stderr>',
        ):
            with self.subTest(text=text):
                self.assert_not_quoted(text)

    def test_an_id_on_both_tags_settles_where_a_block_ends(self):
        text = '<pasted_content id="7">x</pasted_content> No, wrong</pasted_content id="7"> Use pnpm instead'
        r = self.scan([typed("Build it"), typed(text + ' <pasted_content id="8">y</pasted_content id="8">')])
        self.assertEqual(self.quotes(r), ["[pasted text] Use pnpm instead [pasted text]"])
        self.assertEqual(r["session"]["unquoted_messages"], 0)

    def test_a_real_message_between_blocks_is_quoted_or_counted(self):
        note = "<system-reminder>x</system-reminder>"
        r = self.scan([typed("Build it"), typed(f"{note}No, use pnpm{note}")])
        self.assertEqual(r["corrections"], [])
        self.assertEqual((r["session"]["unquoted_messages"], r["session"]["user_turns"]), (1, 2))
        # Separate text blocks, and blocks of different kinds, leave no doubt.
        parts = [{"type": "text", "text": t} for t in (note, "No, use pnpm", note)]
        r = self.scan([typed("Build it"), typed(parts), typed(f"{note}{note}No, stop<ide_selection>x</ide_selection>")])
        self.assertEqual(self.quotes(r), ["No, use pnpm", "No, stop"])
        self.assertEqual(r["session"]["unquoted_messages"], 0)

    def test_a_slash_command_with_arguments_is_read(self):
        command = "<command-message>plan</command-message>\n<command-name>/plan</command-name>\n"
        r = self.scan([user("Build it"), user(command + "<command-args>No, use pnpm</command-args>"),
                       user("<system-reminder>x</system-reminder>" + command + "<command-args>use yarn instead</command-args>"),
                       user(command)])
        self.assertEqual(self.quotes(r), ["No, use pnpm", "use yarn instead"])
        self.assertEqual((r["session"]["unquoted_messages"], r["session"]["user_turns"]), (0, 3))

    def test_sidechain_messages_in_the_main_file_are_not_the_user(self):
        queued_side = {**queued("No, wrong"), "isSidechain": True}
        r = self.scan([user("Always stop", isSidechain=True), typed("Build it", isSidechain=False),
                       user("No, wrong", isSidechain=True), queued_side, {**prompt(), "isSidechain": True},
                       typed("No, use pnpm", isSidechain=False)])
        self.assertEqual(self.quotes(r), ["No, use pnpm"])
        self.assertEqual(r["standing_instructions"], [])
        self.assertEqual(r["session"]["first_prompt"], "Build it")
        self.assertEqual(r["totals"]["permission_prompts"]["total"], 1)

    # Odd records are skipped and counted, never fatal, and what follows is still read.
    def assert_skipped(self, odd):
        after = [typed("No, use pnpm"), prompt()]
        r = self.scan([typed("Build it"), odd, *after], {"agent-a.jsonl": [odd, prompt()]})
        self.assertEqual(r["session"]["skipped_records"], 1)
        self.assertEqual(r["subagents"][0]["skipped_records"], 1)
        self.assertEqual(self.quotes(r)[-1], "No, use pnpm")
        self.assertEqual(r["totals"]["permission_prompts"]["total"], 2)
        return r

    def test_a_line_that_is_a_list_is_skipped(self):
        self.assert_skipped([1, 2])

    def test_a_text_block_holding_null_is_skipped_and_the_text_beside_it_kept(self):
        r = self.assert_skipped(typed([{"type": "text", "text": None}, {"type": "text", "text": "No, stop"}]))
        self.assertEqual(self.quotes(r), ["No, stop", "No, use pnpm"])

    def test_a_permission_source_of_null_is_skipped(self):
        self.assert_skipped(prompt(source=None))

    def test_a_known_record_in_an_unknown_shape_is_skipped(self):
        self.assert_skipped({"type": "assistant", "timestamp": TS, "message": {"content": 5}})

    def test_runtime_text_is_not_taken_as_the_first_prompt(self):
        r = self.scan([user("Continue the summary", isCompactSummary=True), typed("Build it")])
        self.assertEqual(r["session"]["first_prompt"], "Build it")

    # Good input: the user's words must survive the filter.
    def test_real_corrections_are_kept(self):
        r = self.scan([
            typed("Build it"),
            typed("No, that is wrong"),
            typed([{"type": "text", "text": "<system-reminder>Always stop.</system-reminder>"},
                   {"type": "text", "text": "Use pnpm instead"}]),
            typed("Why did it say [Request interrupted by user] again?"),
        ])
        self.assertEqual(self.quotes(r), ["No, that is wrong", "Use pnpm instead",
                                          "Why did it say [Request interrupted by user] again?"])
        self.assertEqual(r["standing_instructions"], [])
        self.assertEqual(r["session"]["user_turns"], 4)

    def test_plain_no_and_curly_apostrophes_count_as_corrections(self):
        said = ["No, use pnpm", "No.", "no", "Don\u2019t push yet", "That\u2019s not it"]
        r = self.scan([typed("Build it")] + [typed(t) for t in said] + [typed("There is no hurry"), typed("Looks good")])
        self.assertEqual(self.quotes(r), said)

    def test_transcripts_that_record_no_origin_still_work(self):
        r = self.scan([user("Build it"), user("Actually, undo that"), user("Another Claude session sent a message: no, stop")])
        self.assertEqual(self.quotes(r), ["Actually, undo that"])

    def test_messages_sent_while_the_agent_works_are_read(self):
        r = self.scan([typed("Build it"), queued("Stop, wrong folder"),
                       queued([{"type": "text", "text": "Never touch main"}])])
        self.assertEqual(self.quotes(r), ["Stop, wrong folder"])
        self.assertEqual(r["standing_instructions"][0]["quote"], "Never touch main")
        self.assertEqual(r["session"]["user_turns"], 3)

    def test_text_the_user_sent_but_did_not_type_is_marked(self):
        r = self.scan([typed("Build it"), typed("No, revert it", textNotTyped=True), typed("No, wait")])
        self.assertEqual([c.get("not_typed", False) for c in r["corrections"]], [True, False])

    def test_verify_text_matches_text_that_json_escapes(self):
        r = self.scan([typed('Call it "Fern"\nplease')], None, "--verify-text", 'it "Fern"')
        self.assertTrue(r["verify_text_found"])
        r = self.scan([typed("Build it")], None, "--verify-text", "something else")
        self.assertFalse(r["verify_text_found"])


if __name__ == "__main__":
    unittest.main()
