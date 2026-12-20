<!-- SPDX-License-Identifier: MIT. Part of the create-visual skill. Copyright (c) 2026 Keith Crawford. -->

# Figures for create-visual

`assets/page.html` holds one working example of each figure, marked with a `<!-- FIGURE: ... -->` comment. Copy the one you need and change its content. This file says when to use each and how to get the numbers right.

## Pick the figure from the question

| Question | Figure | In the template |
| --- | --- | --- |
| How many, by status? | Tiles: one per status, each with its total ("9 of 12") and a status chip | `tiles` |
| How does each item compare with a target or with the others? | Horizontal bars in a table, sorted, with a target tick | `bars against a target` |
| What differs between two or three options, or before and after a change? | One card per option, the same rows in the same order | `comparison` |
| Is each requirement covered, for each system or framework? | Matrix: a status chip in every cell | `coverage matrix` |
| What happened when, and how long did each part take? | SVG timeline, spans to scale | `timeline` |
| Who does what, in what order? | SVG flow, a verb on every arrow | `flow` |
| What are the parts of a system and how do they connect? | Zones of component cards, then a table of links with a verb each | `architecture` |
| Many rows the reader looks things up in | A plain table inside `<details open>`, in a `div class="scroll"` | `Method and detail` |

Up to about 7 rows or cases per figure. More than that: show the top ones and put the rest in `<details open>`, or group them.

## Rules for every figure

- **Put the comparison on a shared baseline.** Readers judge position on a common scale more accurately than length, and both far more accurately than color. In a stacked bar only the first segment has a common baseline: lead with the segment the claim is about, or draw one aligned column of bars per category.
- **Start with gray.** Draw every mark in `--neutral-mark`, then give one accent color to the marks the takeaway is about. A legend with more than three colors means the figure is doing two jobs: split it.
- **Each value appears once,** in text beside its mark. Put a label inside a mark only when it fits with padding, and then not beside it as well.
- **Separate touching segments with a 2px gap** in the surface color, not a border. Bars are at most 24px thick.
- **Marks contrast at least 3:1 with their background, and text 4.5:1** (WCAG 1.4.11 and 1.4.3). Work the ratio out; don't judge it by eye. A pale tint for "low" usually fails. The template's palette passes on `--card` and `--page`; `--neutral-mark` on `--surface-1` is the closest call.
- **Ordered categories take one hue, light to dark:** low, medium and high, or tiers. Unordered ones take the series colors.

## Status chips

One word per status, the same word everywhere on the page, taken from the source.

| Class | Use for |
| --- | --- |
| `chip good` | Met, effective, on time, added |
| `chip warn` | Partial, due soon, changed |
| `chip bad` | Gap, overdue, removed |
| `chip crit` | Failed, broken. Use rarely |
| `chip none` | Not in scope, not tested, none |

## Bars

`<div class="bar" style="--v:25;--t:90"><i></i><b></b></div>` draws a bar 25% long with a target tick at 90%. `--v` and `--t` are numbers from 0 to 100. Leave out `<b></b>` when there is no target. Always print the value beside the bar ("1 of 4"), so the page reads without the bar.

For a value that isn't a share, scale to the largest value in the set: `--v` = value / largest * 100, rounded. Say in the caption what the full width stands for.

## Timeline

The example is 960 wide with the line from x = 40 to x = 920, so 880 units of width.

1. Pick the unit that fits the data: days for dates, hours or minutes for times. Take the first and last points. `full` = the span between them in that unit; you may round `full` up to a round number so the axis ticks are round.
2. For each point, x = 40 + 880 * (units since the first point / `full`), rounded.
3. A span is a `<rect>` from its start x to its end x. Label it with its length, worked out from the source's dates or times, under the line.
4. Put each event's name above the line and its date below. When two labels would overlap (x less than about 90 apart), move one to a second row at y = 34 or y = 132, or use `text-anchor="end"`.
5. Write the `aria-label` as a sentence that gives the first and last points and the main spans. Put every date and time in a table under the figure or in `<details open>`, so nothing is only in the drawing.

Check: every x you wrote matches step 2, and every length label matches the source. List the arithmetic under the "numbers match" check.

**Elapsed time per case** (how long each of several cases took): one row per case in one SVG, all starting at x = 40 on the same scale, 46 apart, with the `viewBox` height raised to fit. Each row has its label on a line above the bar, a `<rect>` per phase in a series color, and the target as one dashed vertical line through all rows. Mark a span too short to see (under about 8 wide) with a dot at its end and print its length in the label.

If the points span very different scales (hours and months), don't force one scale: draw two timelines, or say "not to scale" in the caption and keep the order right.

## Flow

Boxes are 180 wide and 56 high on one row, 90 apart. Up to four boxes fit on a row at 960; for more, add a second row 90 lower and raise the `viewBox` height. Each arrow is a `<line>` with `marker-end="url(#arr)"` and a verb label above its middle. A decision is two arrows leaving one box, each labelled with its condition. Use a tinted box (`fill="var(--good-bg)"`) only for the end state.

Keep `id="arr"` unique: if a page has two flows, name the second marker `arr2`.

Past about 8 boxes, or when arrows would cross, switch to the overview-then-detail pattern: a short flow of the main stages, then a card or table per stage.

## Architecture

Group components into zones (client, service, data; or team, system, vendor) with `div class="zone"`, one `div class="comp"` per component, its series color by zone or owner. Put each connection in the table under the zones as From, Verb, To. Cards carry names and one line of role, not paragraphs. Draw an SVG flow instead only when the order of steps is the point.

## Change review

A before-and-after page for a code change, a policy revision or a configuration change. Lead with what changed and why in one sentence, then counts as tiles (files or sections added, changed, removed), then the comparison cards for the parts whose behavior changed, then a table of every changed item with a status chip (`good` added, `warn` changed, `bad` removed). Verify every count against the source diff before writing it, and name the source revision in the claims table.

## Recap

A page that rebuilds the mental model of a piece of work for someone coming back to it. Lead with what the work is and where it stands, then the architecture or flow figure, a timeline of what happened in the window (default two weeks), the decisions with their dates, and what is open next as the source states it. Don't infer next steps the source doesn't name.

## Trend by period

One measure across a few periods (months, quarters), several measures side by side. Use small multiples: one bar table per measure in `div class="grid2"`, one row per period, each table scaled to its own largest value. Earlier periods use `class="bar neutral"`; the period the question is about uses the plain `bar`, so the accent falls on it. Print each value beside its bar and give the change from the period before as a number ("15, up from 4"). Tables under `grid2` keep header cells on one line; if a column still clips at 760 wide, shorten its header.

For a page whose question is "did X get worse?" and whose source states no conclusion, headings give what changed and by how much, never the verdict: "Q4 had the most breaches: 15, up from 4", not "Q4 got worse".

## Charts the template doesn't have

A trend over many points: draw an SVG `<polyline>` over a baseline, label the first and last values directly, and mark the target as a dashed line. No more than three series. If the runtime has a charting skill or guide, read it for the form and mark rules, but keep this skill's palette, frame and no-network rule.

If a figure needs a library, it is out of scope: simplify the figure.

## Text inside SVG

SVG text doesn't wrap. Keep labels under about 22 characters for a 180-wide box, or split them into two `<text>` lines. Write `&amp;`, `&lt;` and `&gt;` for `&`, `<` and `>` everywhere in the page.
