#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Keith Crawford. Ships with the retro skill, github.com/tsudo/skills
"""Read-only scan of one Claude Code session transcript for the retro skill.

Finds <projects-dir>/*/<session-id>.jsonl, reads it and its subagent
transcripts (agent-*.jsonl under <session-id>/subagents/), and prints one JSON
object of evidence: corrections in the user's own words, tool errors, hook
denials, permission prompts, retry loops, oversized tool results, skills,
agents, MCP servers, and files touched. It writes nothing.

Lists stop at --max-items. "totals" holds the true count of each, for the main
session and its subagents, and "truncated" names the lists that were cut.

The transcript format is internal to Claude Code and can change between
versions. Unknown record shapes are skipped and counted, never fatal.

Usage:
  session-scan.py --session-id <id> [--projects-dir DIR] [--transcript FILE]
                  [--verify-text TEXT] [--max-items N]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from datetime import datetime
from pathlib import Path

LARGE_RESULT_BYTES = 20_000
RETRY_RUN = 3

CORRECTION = re.compile(
    r"\bno(?=[,.!]|\s*$)|"
    r"\b(not that|wrong|don['\u2019]?t|do not|stop|wait|hold on|undo|revert|"
    r"instead|i said|i asked|already (said|told)|again|actually|that['\u2019]?s not|"
    r"why did you|you (missed|forgot|skipped)|should have|shouldn['\u2019]?t have)\b",
    re.IGNORECASE,
)
STANDING = re.compile(r"\b(always|never|from now on|every time|going forward|default to)\b", re.IGNORECASE)
HOOK_DENY = re.compile(r"(hook|PreToolUse|PostToolUse|check-[\w-]+\.sh).{0,200}(denied|blocked|refused|deny)", re.IGNORECASE | re.DOTALL)
# Injected text that is not the user typing, for records that carry no origin. Reminder and
# command tags are stripped, not skipped, because the user's words can sit beside them.
SKIP_PREFIXES = (
    "Base directory for this skill", "<task-notification", "[SYSTEM NOTIFICATION",
    "This session is being continued from a previous conversation",
    "Another Claude session sent a message", "Task (from the session that started this one)",
    "Background (from the session that started this one)",
)
# Blocks of text the user did not write. A paste is replaced by a marker, the rest are removed.
BLOCK_NAMES = (
    r"(system-reminder|local-command-(?:stdout|stderr|caveat)|side-sessions-event|widget_context_hint|"
    r"artifact-view-context|bash-input|bash-stdout|bash-stderr|ide_selection|ide_opened_file|teammate-message|"
    r"user-prompt-submit-hook|pasted_content)")
BLOCK_TAG = re.compile(r"<(/?)" + BLOCK_NAMES + r"(?=[\s>])[^<>]*>")
# Anything that starts like a known tag, whole or not.
BLOCK_TAG_START = re.compile(r"<\s*/?\s*" + BLOCK_NAMES, re.IGNORECASE)
# The runtime gives each paste a random id, on both tags, that the pasted text cannot predict.
PASTE = re.compile(r"""<pasted_content id=(["'][^"'<>]+["'])>.*?</pasted_content id=\1>""", re.DOTALL)
COMMAND_TAG = re.compile(r"<\s*/?\s*command-(?:name|message|args)", re.IGNORECASE)
COMMAND_ARGS = re.compile(r"<command-args>(.*)</command-args>", re.DOTALL)
COMMAND_LABEL = re.compile(r"<(command-name|command-message)>.*?</\1>", re.DOTALL)
# The agent's lines the user is replying to.
QUOTED_REPLY = re.compile(r"<!-- reply \d+ -->\n(?:>[^\n]*(?:\n|$))*")
LEADING_REPLY = re.compile(r"\A\s*" + QUOTED_REPLY.pattern)
# Lists cut at --max-items; every one gets a true count in "totals".
CAPPED = (
    "corrections", "standing_instructions", "answers", "tool_errors", "hook_denials", "permission_denials",
    "permission_prompts", "retry_loops", "large_results", "skills", "agents", "files_written",
)


def find_transcript(session_id: str, projects_dir: Path) -> Path | None:
    hits = sorted(projects_dir.glob(f"*/{session_id}.jsonl"))
    return hits[0] if hits else None


def texts_of(content) -> list[str]:
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                if isinstance(block.get("text"), str):
                    parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return parts
    return []


def text_of(content) -> str:
    return "\n".join(texts_of(content))


def has_unreadable_text(content) -> bool:
    return isinstance(content, list) and any(
        isinstance(b, dict) and b.get("type") == "text" and not isinstance(b.get("text"), str) for b in content)


def origin_of(rec: dict) -> str | None:
    origin = rec.get("origin")
    return origin.get("kind") if isinstance(origin, dict) else None


def from_user(rec: dict, text: str, origin_recorded: bool) -> bool:
    """False when the runtime wrote this record: notices, summaries, messages from other agents."""
    if rec.get("isMeta") or rec.get("isCompactSummary") or text.lstrip().startswith(SKIP_PREFIXES):
        return False
    if origin_of(rec):
        return origin_of(rec) == "human"
    # Where this version marks the user's messages, an unmarked one is not theirs, apart from slash
    # commands. Older versions and headless runs mark nothing, so there the filters above decide.
    return not origin_recorded or text.lstrip().startswith("<command-")


def strip_blocks(text: str) -> str | None:
    """Remove the blocks the user did not write. None when there is any doubt where one ends.

    A block can hold a literal tag, so that text from inside it looks as if it came after it. So a
    message is readable only if every known tag in it is whole, each block is closed by the next tag,
    and no text stands between two blocks of one kind. The id on a paste settles where the paste
    ends, but only in a message with no other block, since another block could hold a made-up paste.
    """
    rest, pastes = PASTE.subn("[pasted text]", text)
    if pastes:
        return None if BLOCK_TAG_START.search(rest) else rest
    tags = list(BLOCK_TAG.finditer(text))
    if len(tags) != len(BLOCK_TAG_START.findall(text)) or len(tags) % 2:
        return None
    kept, pos = [], 0
    closed: dict[str, int] = {}  # kind -> how much was kept when a block of that kind last closed
    for start, end in zip(tags[::2], tags[1::2]):
        name = start.group(2)
        if start.group(1) or not end.group(1) or end.group(2) != name:
            return None
        kept.append(text[pos:start.start()])
        if name in closed and "".join(kept[closed[name]:]).strip():
            return None
        if name == "pasted_content":
            kept.append("[pasted text]")
        closed[name] = len(kept)
        pos = end.end()
    return "".join(kept) + text[pos:]


def user_words(text: str) -> str | None:
    """What the user wrote in one text block. None when it cannot be told apart from injected text."""
    text = strip_blocks(LEADING_REPLY.sub("", text))
    if text is None:
        return None
    text = text.strip()
    if text.startswith(("<command-name>", "<command-message>")):
        args = COMMAND_ARGS.search(text)
        text = COMMAND_LABEL.sub("", COMMAND_ARGS.sub("", text)).strip()
        if COMMAND_TAG.search(text):
            return None
        text = (text + " " + args.group(1).strip()).strip() if args else text
    elif COMMAND_TAG.search(text):
        return None
    return "" if text.startswith(SKIP_PREFIXES) else QUOTED_REPLY.sub("", text).strip()


def clip(s: str, n: int = 300) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[: n - 1] + "…"


def parse_ts(s: str | None):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def records(path: Path):
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except (ValueError, RecursionError):
                rec = None
            yield rec if isinstance(rec, dict) else {"type": "__unparsed__"}


def scan_file(path: Path, max_items: int, is_main: bool) -> dict:
    tools = collections.Counter()
    mcp = collections.Counter()
    tool_names: dict[str, str] = {}
    tool_inputs: dict[str, dict] = {}
    seq: list[tuple[str, bool]] = []
    out = {
        "tool_errors": [], "hook_denials": [], "permission_denials": [], "permission_prompts": [],
        "large_results": [], "skills": [], "agents": [], "files_written": set(), "corrections": [],
        "standing_instructions": [], "answers": [], "interrupts": 0, "user_turns": 0, "unquoted_messages": 0, "assistant_turns": 0,
        "skipped_records": 0, "first_prompt": None, "first_ts": None, "last_ts": None, "cwd": None,
    }

    totals = collections.Counter()

    def add(key, item):
        totals[key] += 1
        if len(out[key]) < max_items:
            out[key].append(item)

    def add_user_text(source: dict, content, ts, origin_recorded: bool):
        """Record one message, if it is the user's. `source` is the record that carries its origin."""
        text = text_of(content)
        if text.lstrip().startswith("[Request interrupted by user"):
            out["interrupts"] += 1
            return
        if not text.strip() or not from_user(source, text, origin_recorded):
            return
        words = [user_words(t) for t in texts_of(content)]
        clean = "\n".join(w for w in words if w)
        if None in words:
            out["unquoted_messages"] += 1
            if not clean and origin_of(source) == "human":
                clean = "[message not quoted: unclear which words are the user's]"
        if not clean:
            return
        out["user_turns"] += 1
        entry = {"ts": ts, "quote": clip(clean, 400)}
        if source.get("textNotTyped"):
            entry["not_typed"] = True
        if out["first_prompt"] is None:
            out["first_prompt"] = clip(clean, 300)
        elif CORRECTION.search(clean):
            add("corrections", entry)
        if STANDING.search(clean):
            add("standing_instructions", entry)

    messages = []  # (record with the origin, content, timestamp, version), judged once the file is read

    def read(rec: dict):
        rtype = rec.get("type")
        ts = rec.get("timestamp") if isinstance(rec.get("timestamp"), str) else None
        if ts:
            out["first_ts"] = out["first_ts"] or ts
            out["last_ts"] = ts
        out["cwd"] = out["cwd"] or rec.get("cwd")
        msg = rec.get("message") if isinstance(rec.get("message"), dict) else None

        decision = rec.get("permissionDecision")
        if isinstance(decision, dict):
            src = decision.get("source")
            if decision.get("decision") not in (None, "accept"):
                add("permission_denials", {"ts": ts, "decision": decision})
            elif not isinstance(src, str):
                out["skipped_records"] += 1  # an accept that does not say who gave it
            elif src.startswith("user_"):
                add("permission_prompts", {"ts": ts, "source": src, "scope": decision.get("grantScope")})

        if rtype == "assistant" and msg:
            out["assistant_turns"] += 1
            for block in msg.get("content") or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name = block.get("name", "?")
                inp = block.get("input") or {}
                tools[name] += 1
                tool_names[block.get("id", "")] = name
                tool_inputs[block.get("id", "")] = inp
                if name.startswith("mcp__"):
                    mcp[name.split("__")[1]] += 1
                if name == "Skill":
                    add("skills", {"skill": inp.get("skill"), "args": clip(str(inp.get("args", "")), 160)})
                elif name in ("Agent", "Task"):
                    add("agents", {"type": inp.get("subagent_type", "general-purpose"), "description": inp.get("description")})
                elif name in ("Write", "Edit", "NotebookEdit"):
                    p = inp.get("file_path") or inp.get("notebook_path")
                    if isinstance(p, str) and p:
                        out["files_written"].add(p)
        elif rtype == "user" and msg:
            content = msg.get("content")
            if has_unreadable_text(content):
                out["skipped_records"] += 1
            blocks = content if isinstance(content, list) else []
            results = [b for b in blocks if isinstance(b, dict) and b.get("type") == "tool_result"]
            for b in results:
                tid = b.get("tool_use_id", "")
                name = tool_names.get(tid, "?")
                body = text_of(b.get("content"))
                size = len(body.encode("utf-8", errors="replace"))
                err = bool(b.get("is_error"))
                tur = rec.get("toolUseResult")
                if name == "AskUserQuestion" and isinstance(tur, dict) and tur.get("answers"):
                    add("answers", {"ts": ts, "answers": tur["answers"]})
                seq.append((name, err))
                if size > LARGE_RESULT_BYTES:
                    add("large_results", {"tool": name, "bytes": size, "input": clip(json.dumps(tool_inputs.get(tid, {})), 160)})
                if err:
                    entry = {"ts": ts, "tool": name, "error": clip(body, 300)}
                    if HOOK_DENY.search(body):
                        add("hook_denials", entry)
                    else:
                        add("tool_errors", entry)
            # Older versions kept a subagent's messages in the main file, marked as a sidechain.
            if results or not is_main or rec.get("isSidechain"):
                return
            messages.append((rec, content, ts, str(rec.get("version"))))
        elif rtype == "attachment" and is_main and not rec.get("isSidechain"):
            # A message the user sends while the agent is working is stored as an attachment.
            att = rec.get("attachment")
            if isinstance(att, dict) and att.get("type") == "queued_command":
                if has_unreadable_text(att.get("prompt")):
                    out["skipped_records"] += 1
                messages.append((att, att.get("prompt"), ts, str(rec.get("version"))))
        elif rtype == "__unparsed__":
            out["skipped_records"] += 1

    for rec in records(path):
        try:
            read(rec)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError):
            out["skipped_records"] += 1  # a known record in a shape this script does not know

    marking = {version for source, _, _, version in messages if origin_of(source) == "human"}
    for source, content, ts, version in messages:
        add_user_text(source, content, ts, version in marking)

    retries, run_name, run_len, run_err = [], None, 0, 0
    for name, err in seq + [("__end__", False)]:
        if name == run_name:
            run_len += 1
            run_err += err
            continue
        if run_name and run_len >= RETRY_RUN and run_err:
            retries.append({"tool": run_name, "consecutive_calls": run_len, "errors": run_err})
        run_name, run_len, run_err = name, 1, int(err)

    out["tools"] = dict(tools.most_common())
    out["mcp_servers"] = dict(mcp.most_common())
    out["retry_loops"] = retries[:max_items]
    totals["retry_loops"] = len(retries)
    totals["files_written"] = len(out["files_written"])
    out["files_written"] = sorted(out["files_written"])[:max_items]
    out["totals"] = totals
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session-id", help="Claude Code session id (${CLAUDE_SESSION_ID} in a skill)")
    ap.add_argument("--projects-dir", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--transcript", help="explicit transcript path; overrides --session-id lookup")
    ap.add_argument("--verify-text", help="text known to be in this session; reported as found or not")
    ap.add_argument("--max-items", type=int, default=25)
    a = ap.parse_args()

    if a.transcript:
        main_path = Path(a.transcript)
    elif a.session_id:
        main_path = find_transcript(a.session_id, Path(a.projects_dir))
    else:
        ap.error("give --session-id or --transcript")
    if not main_path or not main_path.is_file():
        print(json.dumps({"ok": False, "error": f"transcript not found for session {a.session_id!r} under {a.projects_dir}"}))
        return 1

    main_scan = scan_file(main_path, a.max_items, is_main=True)
    sub_dir = main_path.with_suffix("") / "subagents"
    subagents, sub_scans = [], []
    for sp in sorted(sub_dir.rglob("agent-*.jsonl")) if sub_dir.is_dir() else []:
        s = scan_file(sp, a.max_items, is_main=False)
        sub_scans.append(s)
        subagents.append({
            "file": sp.relative_to(sub_dir).as_posix(), "skipped_records": s["skipped_records"], "tools": s["tools"], "tool_errors": s["tool_errors"],
            "hook_denials": s["hook_denials"], "permission_denials": s["permission_denials"],
            "permission_prompts": s["permission_prompts"], "retry_loops": s["retry_loops"],
            "large_results": s["large_results"], "files_written": s["files_written"],
        })

    totals = {}
    for key in CAPPED:
        in_main, in_subs = main_scan["totals"][key], sum(s["totals"][key] for s in sub_scans)
        totals[key] = {"main": in_main, "subagents": in_subs, "total": in_main + in_subs}
    truncated = [k for k in CAPPED if any(s["totals"][k] > len(s[k]) for s in [main_scan, *sub_scans])]

    t0, t1 = parse_ts(main_scan["first_ts"]), parse_ts(main_scan["last_ts"])
    verify = None
    if a.verify_text:
        raw = main_path.read_text(encoding="utf-8", errors="replace")
        # The file holds JSON, so quotes, line breaks and some letters are stored escaped.
        forms = {a.verify_text, *(json.dumps(a.verify_text, ensure_ascii=e)[1:-1] for e in (True, False))}
        verify = any(form in raw for form in forms)

    report = {
        "ok": True,
        "transcript": str(main_path),
        "verify_text_found": verify,
        "session": {
            "cwd": main_scan["cwd"],
            "first_ts": main_scan["first_ts"],
            "last_ts": main_scan["last_ts"],
            "duration_min": round((t1 - t0).total_seconds() / 60, 1) if t0 and t1 else None,
            "user_turns": main_scan["user_turns"],
            "assistant_turns": main_scan["assistant_turns"],
            "interrupts": main_scan["interrupts"],
            "unquoted_messages": main_scan["unquoted_messages"],
            "first_prompt": main_scan["first_prompt"],
            "skipped_records": main_scan["skipped_records"],
        },
        "totals": totals,
        "truncated": truncated,
        "corrections": main_scan["corrections"],
        "standing_instructions": main_scan["standing_instructions"],
        "answers": main_scan["answers"],
        "tool_errors": main_scan["tool_errors"],
        "hook_denials": main_scan["hook_denials"],
        "permission_denials": main_scan["permission_denials"],
        "permission_prompts": main_scan["permission_prompts"],
        "retry_loops": main_scan["retry_loops"],
        "large_results": main_scan["large_results"],
        "skills": main_scan["skills"],
        "agents": main_scan["agents"],
        "mcp_servers": main_scan["mcp_servers"],
        "tools": main_scan["tools"],
        "files_written": main_scan["files_written"],
        "subagents": subagents,
    }
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
