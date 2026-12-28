<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Keith Crawford. Ships with the retro skill, github.com/tsudo/skills -->

# Session Scan

`scripts/session-scan.py` reads one Claude Code session transcript and its subagent transcripts and prints one JSON object. It writes nothing. Standard library only, Python 3.11 or later.

```bash
python3 scripts/session-scan.py --session-id <id> [--verify-text "<phrase>"] [--max-items 25] [--transcript <path>] [--projects-dir <dir>]
```

It looks for `<projects-dir>/*/<session-id>.jsonl` (default `~/.claude/projects`) and reads every `agent-*.jsonl` under `<session-id>/subagents/`. When the transcript is not found it prints `{"ok": false, "error": ...}` and exits 1. Use `--transcript` when the user points to a file.

## Fields

| Field | What it is | How the retro uses it |
| --- | --- | --- |
| `verify_text_found` | Whether `--verify-text` appears in the file | `false` means the wrong transcript; do not use the scan |
| `session` | Working directory, first and last timestamp, `duration_min`, turn counts, `interrupts`, `first_prompt` | Objective and scale; interrupts are friction |
| `totals` | The true count of every list, as `main`, `subagents` and `total` | Take counts from here, never from the length of a list |
| `truncated` | Lists cut at `--max-items`, in the main session or in any subagent | Run again with a higher `--max-items` before drawing on one of these |
| `corrections` | User messages with correction language: no, wrong, instead, I said, why did you, and similar. `not_typed` marks text the user sent without typing it, such as an accepted suggestion | Primary friction evidence; quote the user's words, not `not_typed` ones |
| `standing_instructions` | User messages with always, never, from now on, default to | Candidate instruction or memory |
| `answers` | The user's answers to question prompts | Decisions the user made; check they were honored |
| `tool_errors` | Tool results marked as errors, other than hook denials | Wrong commands, missing context, environment quirks |
| `hook_denials` | Error results that name a hook or a check script and say denied or blocked | A guard caught something; was the rule already known? |
| `permission_denials` | Permission decisions other than accept | An action the user or a policy refused |
| `permission_prompts` | Accepts that came from the user rather than configuration | Prompt friction; candidates for an allowlist |
| `retry_loops` | The same tool three or more times in a row with at least one error | Guessing before reading |
| `large_results` | Tool results over 20 KB | Wasted context: a read that could have been narrower |
| `skills`, `agents`, `mcp_servers`, `tools` | What ran | Which skills to judge in the Process section |
| `files_written` | Write, Edit, and NotebookEdit targets | Evidence for the check against the disk |
| `subagents` | Each subagent's tools, errors, hook denials, permission prompts and denials, retry loops, large results, and files | Whether a delegated task's brief worked |

## Limits

- The transcript format is internal to Claude Code. Record types the script does not know are ignored. `skipped_records`, for the session and for each subagent, counts records it could not read in full: lines that did not parse, and known records with a missing or odd value.
- User messages include the ones sent while the agent was working. Notices, summaries, messages from other agents, pasted text and quoted replies are left out. Where the runtime version does not mark who wrote a message, that rests on known wording, and a new kind of notice can slip through.
- When there is any doubt which words are the user's, the script does not quote them and counts the message in `session.unquoted_messages`. That happens when a known tag is broken, nested or unmatched, or when text stands between two blocks of the same kind. A user who types such a tag is counted too. When the count is above zero, a correction may be missing: look in the conversation.
- **The script cannot promise that every quote is the user's.** Injected text and the user's words share one field, and the script tells them apart by tags it knows. A tag or notice it does not know can be quoted as the user's words, most of all where the runtime does not mark who wrote a message. Text the user copied in without a paste marker reads as theirs. Before a quote becomes a rule, a memory or a ticket, check it against the conversation or ask the user.
- `corrections` is a coarse filter. Judge each one: "no, that's fine" is not a correction.
- Other runtimes keep transcripts in other formats, or not at all. The script does not read them.
