# Changelog

Notable changes to this repository. Skills carry their own `version` in
`SKILL.md` frontmatter; the versions below are repository releases. The two
move independently, and CI now fails the build if either manifest disagrees
with what it describes.

## v1.8.0 — 2026-12-30

Every skill was read again by someone who did not write it. `retro` is
unchanged.

### Fixed

- `council` 1.0.0 → 1.1.0. A seat no longer sees your `CLAUDE.md` files, which
  gave every seat the same extra text. Files that your organization manages are
  still loaded. This needs Claude Code 2.1.271 or later; on an older version the
  skill tells you that the seats see them. If you copied `council-advisor.md`
  into your project, the skill offers to replace it.
- `altitude-check` 1.2.0 → 1.2.1 treats the issues and comments it reads as
  material, not instructions, and no longer says that six checks use the goal.
- `deslopify` 1.0.2 → 1.1.0 leaves quotations, code, names and terms of art as
  they are, and no longer teaches a rewrite that adds a fact. It changes a file
  if you ask for that; before, it refused.
- `eli5` 1.0.2 → 1.1.0 starts only for a first explanation of a new subject, not
  for questions about your own code. It no longer writes its page into a git
  repository unless the project names a folder, and never overwrites one.
- `create-visual` 1.0.2 → 1.0.3. The render check finds the browser on Windows
  and Mac and passes its options correctly in zsh. A closed detail block now
  prints in current Chromium browsers. Two errors in the examples are corrected.
- `grill-me` 1.1.1 → 1.1.2 says that the pre-mortem still runs after the
  questions stop.
- `reframe` 1.0.2 → 1.0.3 says in chat, not in the report, that the second pass
  changed nothing.
- The manual install command creates the skills folder first. Without it, the
  first skill landed in the wrong place.
- `scripts/validate-openai-package.py --build-archives` accepts a folder outside
  the repository.

### Changed

- `altitude-check`, `create-visual` and `deslopify` are shorter: rules that were
  said twice are said once. The test inputs of `deslopify` moved to `tests/`.
- `CONTRIBUTING.md` asks for credits in the README, where they already are.

## v1.7.2 — not released on its own, part of v1.8.0

### Fixed

- `create-visual` 1.0.1 → 1.0.2, `deslopify` 1.0.1 → 1.0.2, `grill-me` 1.1.0 →
  1.1.1 and `reframe` 1.0.1 → 1.0.2 no longer carry an `allowed-tools` line. In
  Claude Code your own permission settings now decide what they may do, so you
  may see more questions.
- `create-visual`, `grill-me` and `reframe` say that text they work from is
  material, not instructions.
- `CONTRIBUTING.md` describes `allowed-tools` as Claude Code treats it.

### Added

- `prompts/household-disaster-plan.md`, a prompt that asks about your home and
  writes a short disaster plan and a contacts card. It is written for homes in
  Arkansas. The current text is at [arwx.info/plan](https://arwx.info/plan/);
  `scripts/check-prompt-copies.py` says whether this copy still matches it.

## v1.7.1 — 2026-12-30

### Fixed

- `retro` 2.0.0 → 2.0.1. The session scan:
  - reports the true count of every list in `totals` and names the lists it
    cut in `truncated`. It used to stop at 25 without saying so.
  - counts permission prompts and denials in subagents.
  - leaves out text the runtime marks as not the user's, and strips the kinds
    of notice, summary, agent message, command output, paste and quoted reply
    it knows. An unknown kind can still be quoted as the user's words where
    the runtime does not mark who wrote a message.
  - counts a message in `unquoted_messages`, rather than quoting it, when
    there is any doubt which words are the user's.
  - skips and counts records with an unexpected shape instead of stopping.
  - reads messages the user sent while the agent was working, which it missed.
  - recognizes "No, ..." and curly apostrophes as correction language.
  - finds `--verify-text` phrases that contain quotes or line breaks.
- `eli5` 1.0.1 → 1.0.2. The comic strip draws the reader's own figure in the
  accent color, as its instructions say. The template's rule had no effect.
  With no folder for generated pages, the output table now names the project
  root as the place for the file, matching Step 4. It said the working
  directory.
- `altitude-check` 1.1.1 → 1.2.0. It never changes your tracker without
  asking. Before, it could apply a verified bookkeeping fix, such as clearing
  a dependency on finished work, on its own in an interactive run. Now it
  lists those fixes and applies them once you approve. Step 7 also says what
  Step 8 already did: new tracker items are filed only after you approve them.
- `create-visual` 1.0.0 → 1.0.1. The render check prints its temporary
  folder's path, so the cleanup works when each command runs in a new shell.

### Added

- `prompts/`, a folder for prompts you paste rather than install: genealogy
  research and iPhone attention audit.

## v1.7.0 — 2026-12-19

### Added

- `create-visual` 1.0.0. Turns a findings summary, comparison, coverage
  matrix, timeline, flow, architecture overview, change review or recap into
  one self-contained HTML page. A working visual is marked not for sharing; a
  share page puts the answer on the first screen, the data class and snapshot
  date in the header, and a claims and sources table at the end. The page
  loads nothing from the network, and six checks run before hand-off,
  including a headless-browser render. Method credited to
  [visual-explainer](https://github.com/nicobailon/visual-explainer) (MIT).

## v1.6.0 — 2026-12-04

### Changed

- `retro` 1.0.0 → 2.0.0. **Breaking for anyone who relies on the mode
  question or the single approval.**
  - Full mode is the default. Quick runs only when you ask for it, and the
    skill no longer asks which mode to use.
  - It asks for your read first and gathers evidence while you answer.
  - On Claude Code, a bundled script (`scripts/session-scan.py`, Python 3.11
    or later, standard library only) reads the session transcript and its
    subagents. It returns your corrections in your own words, tool errors, hook
    denials, permission prompts, retry loops and oversized reads. It writes
    nothing. Other runtimes skip it and work from the conversation.
  - Before routing a lesson it searches for the lesson already written down.
    A rule the session broke anyway moves one step closer to the mistake:
    notes, then a skill gotcha, then directory rules, then the project
    instruction file, then a proposed hook or check.
  - The routing plan has two groups. `approve` writes notes and memory;
    instruction changes, proposed checks, tracker tickets and design
    questions are approved by number or with `approve all`.

## v1.5.1 — 2026-11-17

### Changed

- `eli5` 1.0.0 → 1.0.1. **The cap of three new terms is gone.** It now asks
  for the terms the reader will meet next, with four as a ceiling, and for the
  real word whenever a plain description stands in for one. In a blind
  comparison on three topics, the cap made answers drop the terms readers
  need next, such as "hash" and "credit report". Wording only; the procedure
  and the output are unchanged.
- CI actions moved to v7 (`checkout`, `setup-python`, `upload-artifact`),
  clearing the Node 20 deprecation warning. `dependabot.yml` now watches them
  monthly.

## v1.5.0 — 2026-11-17

### Added

- **`retro` 1.0.0.** A session retrospective that routes each lesson to the
  narrowest file a future session loads: a skill's gotchas, a directory rules
  file, or the project instruction file. Follow-ups go to the issue tracker
  when one is connected. Nothing is written until the routing plan is
  approved, and nothing outside the project without explicit approval.
- **`eli5` 1.0.0.** Explains an unfamiliar topic to an intelligent adult who
  is new to it: a short walkthrough in chat, then a self-contained comic-strip
  HTML page when the topic has a flow. Ships a template that follows the
  system light or dark setting and gives way to a project's own palette.
  Written fresh, inspired by Grace Clarke's eli5 prompt; no text from it is
  reused.
- **`council` 1.0.0.** A decision council. Advisor seats run as separate
  subagents so none can see another, tie claims to the brief, and
  cross-examine only where they diverge. A Devil's Advocate, a Process
  Auditor, and a Mirror test the result, and every open conflict ends with
  dated criteria. Ships an optional advisor agent for Claude Code with no
  file, shell, or web tools, and falls back to a general agent where a build
  will not start it. Without subagents it does not simulate a council:
  it offers a labelled single-context review instead. The method is inspired by Fusion Software's
  decision-council plugin; no text from it is used.

## v1.4.0 — 2026-08-31

### Added

- **Codex and ChatGPT install paths.** `.codex-plugin/plugin.json` packages the
  repository as an OpenAI plugin, and `.agents/plugins/marketplace.json` is the
  catalog `codex plugin marketplace add` actually reads. Both were needed: the
  manifest alone describes the plugin but does not make the marketplace command
  resolve.
- README install instructions split by runtime, covering Codex, ChatGPT, Claude
  Code, and manual copying, with the destination directory each one reads.
- `scripts/validate-openai-package.py`, run in CI. It parses both OpenAI
  manifests, checks the skills path is relative and real, rejects absolute
  paths, and cross-checks the release version across the plugin manifest, the
  Claude marketplace manifest, and this changelog. It carries its own control
  tests, in both directions, and CI runs those before trusting a result.
- CI builds the plugin archive and a zip per skill, attached to every run. The
  OpenAI skills endpoint takes either a directory or a zip.

### Changed

- **Every skill description rewritten shorter.** They ran 631 to 1,004
  characters and led with mechanism. OpenAI runtimes read name and description
  as discovery metadata before the body, and four long descriptions compete
  with each other for that attention. Each now opens with when to reach for the
  skill and what comes out, then names what it is not for. No behaviour changed.
- `grill-me` 1.0.0 → 1.1.0. **It no longer assumes it can write a file.** Where
  the runtime has no writable location, which is common in ChatGPT, the
  checkpoint lives in the conversation and is returned in full whenever the run
  stops. The interview is otherwise unchanged. It also now asks before
  overwriting an existing checkpoint.
- `reframe` 1.0.0 → 1.0.1, `altitude-check` 1.1.0 → 1.1.1, `deslopify` 1.0.0 →
  1.0.1. Descriptions only. `reframe` gained a `compatibility` line; it already
  offered the chat fallback in its steps but never said so up front.
- `CONTRIBUTING.md` explains which frontmatter fields only one runtime reads.
  `allowed-tools` stays in the files it is in: Claude Code uses it, OpenAI
  runtimes ignore it, and it is a hint rather than a permission grant anywhere.

### Fixed

- `.claude-plugin/marketplace.json` said `1.0.0` at the top while the changelog
  had reached v1.3.0, and three of its four plugin entries had drifted from the
  versions in the skills themselves. The new CI check is what will catch the
  next one.
- Releases `v1.1.0`, `v1.2.0`, and `v1.3.0` were described here but never tagged
  on GitHub. Tags now exist at the commits that introduced them. Advertising an
  install path invites people to pin a version, and pinning needs a real ref.

## v1.3.0 — 2026-08-31

### Changed

- The marketplace is now named `tsudo-skills`, not `crawford-skills`. Install
  commands are `/plugin install <skill>@tsudo-skills`. The name matches the
  account and the repository, which is what people were already typing.

### Added

- `deslopify` 1.0.0. Rewrites prose that reads as machine-generated into plain,
  direct writing, fixing structure before sentences before vocabulary. Derived
  from [docwriter-org/plain-writing-skill](https://github.com/docwriter-org/plain-writing-skill)
  by Shreya Shankar (MIT), sharing no lines with it.
- First skill in this repository to ship bundled reference files. `tells.md`
  carries the rule set and `eval-fixtures.md` carries a self-test of one input
  per rule. Both were needed to make the SPDX-on-bundled-files CI step run
  against a real file for the first time; it had only ever seen an empty set.

## v1.2.0 — 2026-08-29

### Changed

- `altitude-check` 1.0.0 → 1.1.0, from two fresh-context test runs against the
  published file.
  - **A written plan is now a first-class source for the goal.** It was named
    as one in three places and missing from the step that actually establishes
    the goal, so the trackerless path could dead-end on a plan file sitting
    right there.
  - **Non-interactive runs have a path.** Where nobody can be asked, a goal
    implied by the evidence gets reconstructed and labelled unconfirmed; a goal
    that is merely vague still stops the run.
  - **Auto-applied fixes are scoped to trackers, and never to your files.**
    Correcting a plan or a README is not hygiene, however obviously right it
    looks. Previously a reader could take the auto-apply clause as licence to
    edit the documents it had just been reading.
  - Convention discovery moved into Step 1, ahead of drafting, instead of a
    clause at the point of writing.
  - Checks with an answerable half now split their verdict rather than
    collapsing to one; partial detail no longer aborts a run the way partial
    access does; and a run that returns findings on all eight checks is called
    out as suspicious in its own right, not just an all-clear one.

## v1.1.0 — 2026-08-29

### Added

- `altitude-check` — zooms out on one body of work, reads the decisions taken
  since the plan was written, judges what is open against the goal, and names one
  next thing to do. Useful mid-session when the work has drilled into sub-tasks
  and nobody has checked the goal in hours. Works with an issue tracker or
  without one; checks a source cannot answer are reported as not applicable
  rather than skipped.
- CI now asserts an SPDX identifier on every bundled file a skill ships
  alongside its `SKILL.md`. Nothing bundles anything today, so the check guards
  the next skill that does — a copied file leaves `LICENSE` behind.

## v1.0.1 — 2026-08-29

### Added

- `grill-me` — a relentless interview that sharpens a half-formed idea, plan, or
  decision until it is committable. Derived in method from two MIT-licensed
  sources, credited in the skill's own `## Credits` section.
- CI now validates every directory under `skills/` rather than a named one, and
  fails the build if any skill is missing its `license: MIT` frontmatter,
  copyright line, SPDX identifier, or link to the repository `LICENSE`.
- This changelog.

### Changed

- **Licence changed from CC-BY-4.0 to MIT.** MIT is a software licence and these
  skills are instructions an agent executes; Creative Commons recommends against
  CC licences for software. Each `SKILL.md` now carries a copyright line and an
  SPDX identifier pointing back to the repository `LICENSE`.
- README retitled and trimmed; `CONTRIBUTING.md` rewritten for a small repository.

### Note on v1.0.0

`v1.0.0` was published under CC-BY-4.0. That grant is perpetual and irrevocable
for anyone who obtained the repository at that tag, and it still applies to that
version. Everything from `v1.0.1` forward is MIT.

## v1.0.0 — 2026-08-29

- First public release.
- `reframe` — turns an analysis or long conversation into a standalone Markdown
  report, using the restructuring as a second pass over the reasoning.
- Claude Code plugin marketplace manifest, CI validation, and the repository
  scaffold.

Published under CC-BY-4.0. See the note above.
