---
name: retro
description: Run a retrospective on the work just done and turn what it taught into changes a future session will actually see - a rule in the project's instruction file, a gotcha on the skill that tripped, a check for a rule that keeps getting broken, a ticket for the follow-up. Asks for your read first while it gathers the evidence, reading the session transcript where the runtime keeps one. One approval covers notes and memory; instruction changes and tickets are approved item by item. Use this when someone asks for a retro, a debrief, what went well or badly, or to capture lessons before closing out. Not for incident post-mortems, code review, or status reports.
license: MIT
compatibility: Standalone. Works best in a project with an agent instruction file such as CLAUDE.md or AGENTS.md, and uses the project's issue tracker when one is connected. An optional script reads Claude Code transcripts (Python 3.11+); elsewhere it works from the conversation. Writes nothing until you answer the routing plan, and only inside the project unless you approve a destination outside it. Where no writable location exists, returns the plan and the proposed text in the conversation.
metadata:
  author: "Keith Crawford"
  version: "2.0.1"
  source-canon: "retro"
  ported: "2026-12-04"
---

# retro

Review the work just done, keep what deserves to last, and put each lesson where the next session will load it.

## When To Use

- A working session is ending and it produced corrections, surprises, or a pattern worth repeating.
- Someone asks for a retro, a debrief, an after-action review, or "what did we learn".
- A run went badly enough that the same mistake is likely to happen again unless something changes.

Do not use this for an incident post-mortem with a timeline and stakeholders, for reviewing code, or for a status update.

## Definitions

- **mode** - full (the default: a drafted review across six sections) or quick (four drafted answers), used only when the user asks for it.
- **routing plan** - the numbered list of proposed writes, each with its destination, split into two approval groups. Nothing is written until the user answers it.
- **instruction file** - a file the agent runtime loads automatically: a project `CLAUDE.md` or `AGENTS.md`, a directory-scoped rules file, or a skill's own `SKILL.md`.
- **mechanism** - something that acts at the moment of a mistake instead of being read beforehand: a hook, a pre-commit check, a CI step, a test, or a step in a script.

## Core Idea

A lesson written somewhere nothing reads changes nothing. A log of learnings feels like progress, but if no future session loads that log, the same mistake comes back. So this skill routes each lesson to the narrowest file that a future session loads at the moment the lesson applies, and drops the lessons that would not change what anyone does.

A lesson that is already written down and was broken anyway does not need a second copy. Its home is too weak, so it moves one step closer to the moment of the mistake.

## What You Need

- The session being reviewed: the current conversation, or a log or transcript the user points to. This skill reviews work it can see; it does not reconstruct a session from memory.
- Optional: write access to the project, the project's issue tracker, a task list from the session.
- Optional, Claude Code only: Python 3.11 or later for `scripts/session-scan.py`, which reads the session transcript from disk, including the parts the conversation has compacted away.

## Procedure

### Step 1 - Ask, and gather at the same time

Use full mode unless the user asked for a quick one, in any wording ("quick retro"). Do not ask which mode.

In one message, start gathering and ask the user for their read:

```text
Retro running - I'm reading the session and the project now.
Meanwhile, your read: what worked, what bugged you, anything that should change?
(Or "nothing", and I'll go from the evidence.)
```

Do not put findings into this question; that anchors the answer. Where the runtime can run the transcript scan in the background, do; otherwise run it before asking, since it takes seconds. Then wait for the reply. The user's words are the primary source, and the evidence corroborates them and fills gaps.

**From the transcript (Claude Code only).** From this skill's directory, run:

```bash
python3 scripts/session-scan.py --session-id ${CLAUDE_SESSION_ID} --verify-text "<a phrase from the user's first message>"
```

When the user points to a transcript file instead, run it with `--transcript <path>` in place of `--session-id`, and take the `--verify-text` phrase from the first user message in that file. Use `python` where `python3` is not the name. The script reads `~/.claude/projects/*/<session-id>.jsonl` and the session's subagent transcripts, writes nothing, and prints JSON: corrections and "always / never" instructions in the user's own words, answers to question prompts, tool errors, hook denials, permission prompts, retry loops, oversized tool results, skills and subagents used, and files written. Lists stop at 25 items: take every count from `totals`, which includes subagents, and when `truncated` names a list you need, run it again with a higher `--max-items`. An item marked `not_typed` was sent by the user but not typed by them, such as an accepted suggestion; do not quote it as their words. Field meanings: `references/session-scan.md`. If `verify_text_found` is `false`, it read the wrong file: say so and do not use it. If the session id is empty, Python is missing, or the runtime is not Claude Code, skip the scan in one line and work from the conversation.

**From the session:**

- Corrections the user gave, and approaches the user confirmed.
- Commands or invocations that failed, and what worked instead.
- Environment quirks and gotchas hit.
- Context that was missing and would have saved a step.
- Deferred work. Read the task list if there is one, and look for phrases such as "next session", "next time", "follow-up", "separate ticket", "later", "not today", "after this ships". Each item becomes a follow-up candidate, so deferred work does not end with the session.

**From the project:**

- Instruction files: `CLAUDE.md`, `AGENTS.md`, and any directory-scoped rules the runtime loads, such as `.claude/rules/`, `.cursor/rules/`, or nested `AGENTS.md` files.
- Skill directories, such as `.claude/skills/` or `.agents/skills/`, in case a lesson belongs on a skill that was used.
- Mechanisms already in place: hook configuration, pre-commit config, CI workflows.
- An existing home for retro notes, such as `docs/retros/` or a `LESSONS.md`. Note its file naming and entry format.
- The project's issue tracker, if one is connected. A tracker counts only if it belongs to this project. A tool connected to some other workspace does not.
- The project's writing conventions, if it has any. Follow them for everything you write.

**Check the session against the project.** Where the session says a file was changed or created, look. Claims the disk cannot show, such as a deploy or a message sent, are listed as unverified rather than missing. Work the session claims but the disk does not show, in whole or in part, is the most important finding of the retro, because lessons drawn from work that does not exist mislead. State it at the top of the review, then carry on; each missing piece becomes a follow-up in the routing plan.

Create nothing yet.

**If the user says "nothing" and the evidence shows nothing durable,** say so in one line and offer to stop. A short clean session rarely earns a retro.

### Step 2 - Draft the review

Merge the user's answer with the evidence. Every finding names its evidence: the user's words, a transcript item, or a file. A finding with no evidence is not a finding.

**Full mode.** Open with the inventory, then draft all six sections in the same message. Skip a section with nothing in it.

```text
What this session shows:

Not on disk: [claimed work the project does not show, or "none"]
Wins:        [things that worked, approaches the user confirmed]
Decisions:   [choices made, with the reason given]
Corrections: [where the user redirected the work]
Failures:    [errors, hook denials, retries, dead ends]
Open items:  [deferred or pending work]
```

1. **Context.** The objective and the constraints that applied.
2. **Outcomes.** What went well and what did not.
3. **Causes.** Why the successes happened, so they can be repeated. Why each failure happened: a wrong assumption, missing context, a skill's guidance, a wrong command, the environment. What signal was missed.
4. **Decisions.** Which decisions mattered, whether the tradeoffs were stated, and whether they hold up with hindsight.
5. **Process.** Where the tools, workflow, or automation helped or created friction. For each skill that was used, tie the friction to the instruction that caused it or the one that was missing.
6. **Takeaways.** The three to five that matter most.

**Quick mode.** Draft four short answers instead: what went well, what didn't, what we learned, what should change (including the deferred work).

The draft and the routing plan go out together, in one message, so the user corrects both in one reply.

### Step 3 - Filter for durability

Drop any insight that:

- only this session needed
- would not change what a future session does
- any competent session would do without being told

If an earlier retro note lists a follow-up this session finished, propose marking it done.

List what you dropped in one line, so the user can pull an item back.

### Step 4 - Check what is already recorded

For each surviving lesson, search for it before routing it. Pick two or three of its most distinctive terms and search the instruction files, skill `SKILL.md` files, rules directories, retro notes, the runtime's memory where it has one, and the mechanisms found in Step 1. One phrase is not enough; the same rule is often worded differently.

- **Not found:** route it normally (Step 5). This includes a rule the user says they gave before ("I said that last week") that no file records: it was never written down, so write it now, and say in the plan's Why line that it was a repeat.
- **Found in a file a future session loads, and the session followed it:** drop it, and say where it lives.
- **Found only somewhere sessions do not load,** such as a package manifest, a wiki, or a retro note: it still needs a home in an instruction file. Retro notes, this skill's own included, are not loaded.
- **Found, and the session broke it anyway:** do not write a second copy. Move it one rung up this ladder, and say which record failed and how:

| Rung | Home | Loads |
| --- | --- | --- |
| 1 | Runtime memory or retro notes | Memory as an index at best; notes never |
| 2 | The `## Gotchas` section of the skill concerned | When that skill runs |
| 3 | A directory-scoped rules file | When work touches that part of the project |
| 4 | The project instruction file | Every session in the project |
| 5 | A mechanism | At the moment of the mistake |

Move one rung from where the record lives, not straight to the top. A rule that was loaded and broken anyway is a rung 5 candidate, since text has had its chance. Propose a mechanism as a follow-up describing what it must catch and when; do not build a hook or CI step inside the retro. Strengthening the existing line (`~`) is also an answer when the line was vague.

- A rule written as a step in a skill's procedure that the session skipped is at rung 2; its next rung is a mechanism, such as a script the skill runs that refuses to continue without the step.
- If a mechanism already exists and caught the mistake, it worked: record that, and propose a new one only where the existing one has a gap, such as running on one machine but not in the project.
- If a follow-up for a mechanism is already open, do not open a second one. Add this session's evidence to it, and say in the plan that it has now been needed twice.

### Step 5 - Propose the routing plan

Give every surviving item one destination and one group.

| Type | Group | Destination | When |
| --- | --- | --- | --- |
| Record | A | The project's retro notes | Context worth keeping that is not a rule |
| Follow-up in notes | A | The retro notes, under a follow-ups heading | A next step, when the project has no tracker |
| Memory | A | The runtime's persistent memory | A preference about working with this user that holds across projects, only where the runtime has one |
| Instruction | B | The narrowest instruction file that loads where the rule applies | A rule every future session should follow without being reminded. Add, strengthen, or remove a line |
| Mechanism | B | A follow-up in the tracker, or in the notes with no tracker | A recorded rule broken again (Step 4, rung 5) |
| Follow-up | B | The project's issue tracker, named in the plan | A concrete next step that needs tracking |
| Design question | B | Raised in the conversation only | A structural question for the user to decide |

Group A only adds to or updates notes and memory, including marking an earlier follow-up done. Group B changes what future sessions load or creates work in a shared tracker, so each item there is approved on its own.

**For an instruction, add a gotcha or amend the step.** When the lesson is a step the skill's procedure is missing, such as "run migrations before deploying", propose a `~` change to that step rather than a gotcha beside it. A gotcha is for a trap around a step that is already right.

**Items that depend on another.** When one Group B item only works if another is written, such as a line in an instruction file that another item creates, say so on the item (`needs B1`). If the item it needs is not approved, do not write the dependent one; list it in the report as not written and why.

When a lesson could be an instruction or a memory, ask whether it is about this project. If it is, it is an instruction: everyone working in the project should follow it, not only this user's sessions.

**For an instruction, choose the narrowest file in this order:**

1. The `## Gotchas` section of the skill the lesson concerns. Propose adding the section if the skill has none.
2. A directory-scoped rules file, when the rule applies to one part of the project. Use an existing one, or propose a new one only in a form the runtime loads, such as a nested `AGENTS.md`.
3. The project instruction file, when it applies to the whole project.
4. A user-level instruction file, only when the user asks for it, since it sits outside the project.

Prefer the instruction file the project already has. If the runtime in use may not load that file, say so in the plan.

If the project has no instruction file, propose creating one at the project root and mark it `(new file)` in the plan. Use the file the runtime in use loads: `CLAUDE.md` for Claude Code, `AGENTS.md` for most other agents. If unsure, ask. A new file opens with the project's name as its title, then one short heading per kind of rule, such as Commands or Conventions. Show the full proposed file in the plan.

Place each line under the existing heading it fits. Where none fits, propose a new heading in the file's existing style. Keep each rule to one line.

**For a record or a follow-up in notes,** use the project's existing retro location, and match its file naming and entry format. With no existing location, propose `retro-YYYY-MM-DD.md`, dated today, at the project root and let the user choose another place. A new notes file opens with a dated title and a one-line summary of the session; include that line in the plan so it is approved with the rest.

Present the plan in this shape, after the draft review:

```text
Dropped as not durable: <one line>
Already recorded and followed: <one line>

Group A - "approve" writes all of these
 A1 [RECORD] "<context>" -> <notes file>
 A2 [MEMORY] "<preference>" -> runtime memory
 A3 [FOLLOW-UP] "<action>" -> <notes file> (no tracker)

Group B - approve by number, or "approve all"
 B1 [INSTRUCTION +] AGENTS.md (new file)
    Why: <one line>
    + <the one-line rule>
 B2 [INSTRUCTION ~] CLAUDE.md, under "## Commands"
    Why: the session ran npm although the rule says pnpm
    - Tests: `pnpm test`
    + Tests: `pnpm test`. Never npm.
 B3 [MECHANISM] repeat of CLAUDE.md "Never npm" (rung 4, broken again)
    -> follow-up: a pre-commit check that rejects package-lock.json
 B4 [FOLLOW-UP] "<action>" -> <tracker and project name>
 B5 [DESIGN] "<question>" -> for you to decide, nothing written

Reply: approve (Group A only) - approve all - approve B1 B4 - drop A2 - edit A1: <text>
```

Use `+` to add a line, `~` to strengthen one, and `-` to remove one the lesson replaces. Number Group A items `A1`, `A2`, and so on, and Group B items `B1`, `B2`.

**Stop here.** Write nothing - no file, no ticket, no memory - until the user answers. This stop holds even when the earlier work ran without pauses. Read the answer this way:

- `approve` writes Group A and nothing in Group B.
- `approve all` writes both groups.
- Numbers select items, in either group. `drop` removes an item; `edit` changes it before writing.
- An item the answer does not cover stays unwritten. A reply about something else is not approval.
- Corrections to the draft review are applied first; an item they change is shown again before it is written.

### Step 6 - Write the approved items

For each approved item:

- Read the target file first. If the line is already there, say so and skip it.
- Make the change in place under the agreed heading. Do not reorganize the rest of the file.
- Create a tracker follow-up with a title, a short description, and a link to the retro notes if any were written. A mechanism follow-up names the rule, where it lives, how it was broken, and the moment the check must act.
- Write nothing the user did not approve, and nothing outside the project unless the user approved that destination.

Where there is no writable location, return each approved item in the conversation as text the user can paste, labeled with its destination.

### Step 7 - Report

```text
Retro complete (full | quick)
  Evidence:            transcript [read | skipped: reason] - user's read [yes | no]
  Not on disk:         N (or none)
  Group A written:     records N - memory N - follow-ups in notes N
  Group B written:     instructions N - mechanisms N - follow-ups N - design questions N
  Moved up a rung:     N
  Dropped:             N not durable - N already recorded and followed
```

## Output

The approved writes from the routing plan, and a completion summary in the conversation. Where nothing is writable, the same items are returned as labeled text.

## What This Skill Does NOT Do

- Does not write anything before the user answers the routing plan, and does not treat silence as approval.
- Does not build hooks, CI steps, or checks. It proposes them as follow-ups.
- Does not run an incident post-mortem. For an incident with a timeline, impact, and stakeholders, use a post-mortem process built for that.
- Does not review code or audit the project. It checks only that the work the session describes is present.
- Does not reconstruct a session it cannot see, or read sessions other than the one under review.
- Does not reorganize or clean up instruction files beyond the approved lines.

## Gotchas

- **Momentum carries across the approval stop.** If the work before the retro ran without pauses, the retro tends to keep going straight into writing. Stop at the routing plan whatever the earlier pace was. `approve` is a word the user types, not a default applied when they say nothing.
- **Instruction files grow until nobody reads them.** Prefer the narrowest file, keep each rule to one line, and remove a rule the lesson replaces.
- **A follow-up in notes is weaker than one in a tracker.** Nothing loads the notes at the moment the follow-up is due. When there is no tracker, say so in the report so the user knows where it went.
- **The newest transcript is often someone else's.** Several sessions share one project directory. Find the transcript by session id and confirm it with `--verify-text`, never by modification time.
- **The transcript format belongs to the runtime and changes between versions.** If the scan comes back empty for a session that clearly did work, say the script may be out of date and work from the conversation.

*`retro` by [Keith Crawford](https://keithcrawford.me), from [github.com/tsudo/skills](https://github.com/tsudo/skills). Copyright (c) 2026 Keith Crawford. `SPDX-License-Identifier: MIT` — full text in [LICENSE](https://github.com/tsudo/skills/blob/main/LICENSE).*
