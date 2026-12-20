<!-- SPDX-License-Identifier: MIT. Part of the create-visual skill. Copyright (c) 2026 Keith Crawford. -->

# Design rules for create-visual

Read this before writing a page. The rules are defaults: break one only when following it makes the page harder to read, and say which and why in the hand-off. The frame, the data class label and the no-network rule are never broken.

## Start from the reader

Do this before choosing a figure. A page laid out in the order of the analysis makes the reader redo the analysis.

1. **Write down the reader, the decision and the questions.** Who reads the page, what they will decide with it, and the two or three questions they must be able to answer. Order the page by those questions.
2. **The first screen answers them.** At 1440 by 900 the reader sees the title, which states the finding, then at most three answers, one per question and two sentences each, then what the measures mean and how much weight the numbers bear.
3. **Limits sit beside the answers,** as short bullets. Method, long tables, and the claims and sources table go last, under a "Reference" rule.
4. **Use the reader's words for ratings and status.** A term coined during the analysis, and the arithmetic behind a rating, go in Reference only. If the reader's word is not the source's, the source changes first: see "Words".

## The page

1. **The first screen is the answer.** A share page opens with the finding in one sentence and the picture or tiles that prove it. A working visual opens with the person's question, as a labelled line ("Question: ..."), and the picture. No decorative banner.
2. **Headings state the takeaway**, not the topic: "Nine of 12 controls have current evidence", not "Evidence status". On a share page the takeaway is the source's. On a working visual a heading or caption states only what is in the data ("In 5 of 6 cases the longer wait came after step 1"), never what it means ("Step 2 is the gap").
3. **One claim per figure.** Each figure sits in `<figure>`; its `<figcaption>` states the claim in one sentence. A second sentence may say how to read it.
4. **Figures lead, words label.** Give every fact a place in a figure (a label, a value, a callout) before it becomes a sentence. No visible paragraph runs over about three lines.
5. **Detail goes last, in `<details open>`:** method, long tables, every sub-check. Always write the `open` attribute. A collapsed block doesn't print: headless Chromium leaves its content out of the PDF even with the template's print rule in place.
6. **Draw the difference.** In a comparison or a change review, show what each option or change adds or removes, side by side on the same scale.
7. **Every number gets a comparison:** the target, the last period, the total it is a share of. Draw what "good" looks like as a reference line or a gray mark.
8. **Never color alone.** State is carried by a word or a shape as well as a color: a chip that says "Gap", a filled or hollow mark.
9. **Cases become small multiples:** the same small figure once per case, on the same scale, not a table of sentences.
10. **Every arrow gets a verb:** `approves`, `sends daily`, `reads`.
11. **Big systems get an overview, then detail.** Past about 12 boxes, draw a 5 to 8 box overview and put the parts in cards below it. Never cram everything into one drawing.
12. **Say what is real and what is illustrative** next to any figure that isn't drawn to scale or that uses a modelled value.
13. **Section links only for 4 or more sections.**
14. **Two groupings, one figure.** When the content is grouped two ways, such as themes and the workstreams that address them, draw one table: a header row per parent, its children beneath, and the bars in one column on one scale. Show the items that span two parents or sit outside any.
15. **Define each measure once,** where it is first used, and make every count name its measure. When two different counts happen to be equal, say that they differ.
16. **Body text runs 45 to 75 characters a line.**

## Words

Follow the project's own writing conventions where they exist. In addition: answer first; one idea per sentence; active voice; one term per thing; absolute dates; spell out an abbreviation once. Owner tables give role and area before the person's name. Severity and status words are the ones the source uses; don't rename them. When the reader needs a different word, the source is changed first and the page rebuilt.

Test each heading: with its figure removed, does it still tell the reader the point? The first words carry the information. Say nothing about how the page was made: no "session", "brief" or "as discussed".

## The frame

Every page keeps these four parts from `assets/page.html`. The `data-cv` attributes are how the checks find them.

| Part | Marked | Holds |
| --- | --- | --- |
| Draft bar | `data-cv="draft"` | Working visual only: "Working draft. Not for sharing." Delete it from a share page |
| Header band | `data-cv="class"`, `data-cv="snapshot"` | The title; the data class as a word; "Snapshot as of YYYY-MM-DD"; "Prepared by: AI agent, directed by `<name>`", where the name is the person running the session |
| Body | | The first-screen answer, then the figures |
| Footer | `data-cv="sources"` | The claims and sources table: each claim, where in the source it comes from, and "Read" if the source states it or "Inferred" if you worked it out from the source's values (a count, a sum, a share, a difference between two dates or times). The path of the source file, or "results in the working session of YYYY-MM-DD". Where the source names the evidence for a finding the page shows (a control ID, a document and section, a ticket, a test result, a commit), carry that reference into the Source column |

The class label uses the exact class word the skill's data class step settled on.

The snapshot date is the date of the data, not the day the page was built. Take the first of these that exists: a date the source states (an `updated` field, an "as of" line), the last commit that touched the source, the file's modified date, or, for results in the conversation, today. Say which in the footer ("snapshot: file modified date"). The file name carries the build date. When the two differ by more than 30 days, add "Page built YYYY-MM-DD" to the header.

Dates on the page follow the project's date format if it has one ("19 Dec 2026"); YYYY-MM-DD is the default. The file name always uses YYYY-MM-DD, so files sort.

The template's "Synthetic example data" label stays only when the data is synthetic.

## The file

- One file. CSS in one `<style>` block. Figures as HTML and CSS or inline `<svg>`. No `<link>`, no `<img>` with a remote source, no web font, no `<iframe>`, no diagram or chart library.
- System fonts, as the template sets them.
- Light theme only. One theme keeps every contrast ratio checkable and prints as drawn. The template's print rules make the same file a clean PDF: don't remove them.
- Scripts are optional and small: sorting a table, for example. Wrap each in `try { ... } catch (e) {}` in its own `<script>` block. Never build content with a script.
- Under 500,000 bytes. If a page is larger, it holds too much detail: cut to summaries.
- Wide tables go in a `div class="scroll"`. Long IDs, paths and hashes get `overflow-wrap: anywhere`.

## Color

Use the CSS variables in the template. Don't write hex values in figures. The palette is neutral on purpose; if the project has its own palette, swap the `:root` values and re-check the contrast ratios in `references/figures.md`.

| Role | Variable | Use |
| --- | --- | --- |
| Header band | `--header` | The band at the top, white text |
| Text | `--text-primary`, `--text-secondary`, `--text-muted` | Body; captions and axis labels; footnotes |
| Surfaces | `--page`, `--card`, `--surface-1` | Off-white page, white cards, bar tracks |
| Series | `--series-1`, `--series-2`, `--series-3` | Entities, such as vendors, frameworks or services, or the phases of a process, in this order. Keep one color per entity across the page. No fourth series: group the rest as "Other" in `--neutral-mark` |
| Baseline | `--neutral-mark` | The comparison, the target, the last period |
| Status | `--good`, `--warning`, `--serious`, `--critical` with their `-bg` and `-text` pairs | Met, partial, gap, failed. Never as series colors. Amber fails contrast as text: use the `-text` variable |

## Never

Gradients, gradient text, glowing or stacked drop shadows, emoji as markers or headings, clip art, fake window chrome (the three dots), centered body text, a chart with no title, a legend when a direct label fits, a pie chart with more than three parts, 3D, animation, a value printed both inside a mark and beside it, a mark that contrasts less than 3:1 with its background, a purple or violet accent picked because it is the default.
