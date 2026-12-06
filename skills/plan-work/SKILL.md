---
name: plan-work
description: Full planning pipeline for a piece of work, run before any implementation - explore the code with subagents, grill the user, explore design alternatives, prototype open questions, write the plan, run review-plan-loop, pause so the user can compact, then present the plan for approval. Use when the user says "plan-work", "plan this properly", "do a full planning pass", or asks for a reviewed plan before anything gets built. Also use with "continue plan-work" to resume after compaction.
---

# Plan Work

Turn a request into a reviewed, approved plan. **Nothing gets implemented here.** The output is a plan file the user has approved.

The pipeline:

| # | Phase | Runs |
| --- | --- | --- |
| 0 | Set up | always |
| 1 | Explore | always |
| 2 | Grill | always |
| 3 | Design alternatives | when there is a non-obvious design choice |
| 4 | Prototype | when building is cheaper than arguing |
| 5 | Write the plan | always |
| 6 | Review loop | **always: no plan is presented unreviewed** |
| 7 | Compaction pause | always |
| 8 | Present and approve | always |

Whenever a conditional phase is skipped, tell the user why in one line and record it in the plan file. Never skip one silently.

**Resuming:** if the user says "continue plan-work" or "resume plan-work", or the conversation was just compacted mid-pipeline, find the plan file (the path the user gives; in plan mode, the plan-mode plan file; otherwise the newest file under `docs/plans/` whose front matter has a `plan-work-status`) and jump to the phase its status points to (see [Status values](#status-values)).

## Calling the other skills

Call each skill with the Skill tool, by its plugin name first, then the bare name if the plugin name isn't available (for example, the skills were copied into `~/.claude/skills`):

- `robbydf:orchestrate-with-subagents` / `orchestrate-with-subagents`
- `robbydf:grilling` / `grilling` (call `grilling`, not `grill-me`: `grill-me` is manual-only and the Skill tool can't call it)
- `robbydf:design-alternatives` / `design-alternatives`
- `robbydf:prototype` / `prototype`
- `robbydf:review-plan-loop` / `review-plan-loop`

When this file overrides a step of one of those skills, the override wins.

## Phase 0: Set up

1. Load **orchestrate-with-subagents**. Its rules apply to every phase: you decide and integrate, while Haiku and Sonnet subagents explore, summarise and do low-to-mid level checks. Set `model` on every Agent call. Reviews, the plan review included, always go to an independent subagent, never to you inline.
2. Create the plan file:
   - **Normally:** `docs/plans/YYYY-MM-DD-<slug>.md` in the repo (create `docs/plans/` if needed). With no repo, use the current directory.
   - **In plan mode:** the plan-mode plan file, which is the only file you may write there.
3. Copy [PLAN-TEMPLATE.md](PLAN-TEMPLATE.md) into it. Fill in the title and **Request** now, and leave the other sections' placeholders until their phase fills them. The template says which phase fills each section.

Write to the plan file as soon as something is settled, not at the end of a phase. It is the handoff that survives compaction, including the auto-compaction that can hit mid-phase, so anything that matters has to be in it.

The template has two kinds of filler. **Hints** are `<!-- ... -->` comments. **Placeholders** are the `<...>` text copied from the template (not angle brackets in real code, such as `Vec<T>`). Before Phase 6, delete the hints and fill every placeholder, or write `None`, in every section except **Review**. **Review** keeps its skeleton until Phase 6 fills it.

**Edits after review.** Once Phase 6 has started, any edit to the plan file other than writing **Review** or the status sets `plan-work-status` back to `reviewing`. That way the Phase 8 gate only has to check the status and the verdict.

## Phase 1: Explore

Send the questions you need answered (where the code lives, how it works today, what it touches, existing conventions and tests) to `haiku` Explore agents, **in parallel, in one message**, each with a short output contract (`file:line` references, under ~200 words). Spot-check the key references yourself. Write a short **Context** section: the relevant files and how they fit together, not a transcript.

Status → `grilling`.

## Phase 2: Grill

Load **grilling** and interview the user until the frontier is empty. Grilling's fact lookups go to `haiku` Explore agents. Append each decision to **Decisions** the moment it is settled, not at the end of the round: the question, the answer, and the reason if one was given.

The frontier must cover scope. If the user hasn't settled the **goals**, **non-goals** (out of scope for now) and **anti-goals** (what the work must not do or make worse), ask about them, each with a recommended answer. Write them into **Goals, non-goals, anti-goals**. Also ask whether implementation should commit after each task, and record the answer in **Decisions**.

Don't move on until the user confirms you share an understanding.

Status → `designing`.

## Phase 3: Design alternatives (conditional)

**Run it** if a decision remains with more than one reasonable shape: an interface, a module boundary, a schema, a data flow, an architecture or a workflow. Load **design-alternatives**. Its design sub-agents run on `sonnet`; you frame the problem, compare the designs and recommend one. If the user picks a design, or agrees to yours or to a hybrid, fill in **Design alternatives**: one table row per design (its lens, its shape, its strengths and weaknesses, and its verdict), then the **Chosen design** paragraph.

**Skip it** if grilling left only one obvious shape. Tell the user in one line, and set **Explored with design-alternatives** to `Skipped: <reason>`. Still fill in the table with the alternatives you weighed informally and why each lost, even if there are only one or two, plus the **Chosen design** paragraph.

Status → `prototyping`.

## Phase 4: Prototype (conditional)

**Run it** if an open question is cheaper to answer by building than by arguing: whether a state model holds up, how a UI should feel, whether an unfamiliar API or library behaves as assumed, or a performance guess. Because a prototype writes files, ask the user before you build it. Load **prototype**, build it with a `sonnet` subagent when it's more than a few lines, and record the question and the verdict under **Prototype**. If the verdict changes a decision or the design, update those sections. **Override:** never do the prototype skill's "fold the validated decision into the real code" step here. The fold becomes a task in the plan. Keep the prototype where it is, or on a `prototype/<name>` branch if the user agrees.

**Skip it** if no question like that remains, or if you are in plan mode (where you can't write files: tell the user they can leave plan mode if they want the prototype). Tell the user in one line and write `Skipped: <reason>` under **Prototype**.

Status → `writing`.

## Phase 5: Write the plan

Write for an implementer who has never seen this codebase or this conversation: a subagent that will see only its own task. Assume it writes idiomatic code once it knows the exact interface and the exact test. What it can't know is what was decided, so the plan records the decisions: the files, the names and signatures, the exact values, and the tests that prove each task.

Fill in, in this order:

1. **File structure.** Every file created or modified, with one responsibility each. Prefer small, focused files, keep files that change together together, and follow the codebase's existing patterns. This locks in the decomposition.
2. **Tasks.** Use the template's task structure.
   - **Right-size.** A task is the smallest unit with its own test cycle that a reviewer could reject while approving its neighbor. Fold setup, configuration and docs into the task that needs them. Each task ends in a deliverable you can test on its own.
   - **Steps.** One action each, with a result you can check: write the failing test, run it and see it fail, implement, run it and see it pass, commit (only if the user agreed to commits). A step is done when the implementer can write exactly one reasonable thing from it:
     - A test step gives the test's name and its assertions, with the exact values.
     - A code step gives the exact signature and file, plus the values the requirements pin. Write a body only for an algorithm the signature and tests don't determine.
     - A verification step gives the command and the output that means it passed.
   - **Interfaces.** What each task consumes from earlier tasks and produces for later ones, with exact names and types. This block is how an isolated implementer learns its neighbors' names.
   - **Delegate.** Pick the implementer and reviewer under orchestrate-with-subagents routing, with a one-line reason:
     - `haiku`: mechanical work (renames, boilerplate, applying a pattern another task already defines).
     - `sonnet`: a well-specified implementation or a fix with a known reproduction.
     - `opus` (inline): judgment-heavy or cross-cutting integration, or work that needs the conversation's context.
     - The reviewer is always a separate subagent: `sonnet` by default, `haiku` for purely mechanical tasks, and `opus` for architecture, security, data migrations, or a public API (the same list as orchestrate-with-subagents).
3. **Delegation at a glance.** One table row per task, plus the final whole-branch review. Waves give the dependency order: tasks in the same wave run in parallel, and no two of them touch the same file. Fill in the totals line, and flag any model choice that was a close call.
4. **Global constraints**, **Review focus**, **Verification** (each goal proved, each anti-goal held), and **Risks and open questions**.

Stay inside the decisions. Anything you added beyond what was agreed goes under **Risks and open questions** for the user to accept or cut.

**Self-check before review.** This is a checklist you run yourself; Phase 6 brings in the independent reviewer. Fix whatever it finds inline.

1. **Coverage.** Every goal and every requirement maps to a task, and every anti-goal maps to a check.
2. **Scope.** No task does a non-goal or breaks an anti-goal.
3. **Gaps and transcripts.** No step decides nothing ("TBD", "handle edge cases", "add validation", "write tests for the above", or a name no task defines). No step contains a body that the signature and tests already determine.
4. **Consistency.** Names, signatures and types match across tasks and their Interfaces blocks.
5. **Delegation.** Every task has a Delegate line, the table matches those lines, and parallel tasks in a wave share no files.
6. **Proportion.** If code blocks make up most of the document, the plan has written the program. Cut the bodies back to signatures, test names and assertions.

Status → `reviewing`.

## Phase 6: Review loop (mandatory)

Load **review-plan-loop** with the plan file as the target, and run it as written (reviewer on `opus` by default, up to 5 rounds), **with two overrides**:

- **Extra checks.** Add these to the reviewer's list of what to check: the tasks deliver every goal; no task does a non-goal or breaks an anti-goal; each task's Delegate model fits its difficulty (too weak a model for judgment-heavy work, or Opus spent on mechanical work); parallel tasks don't conflict over files; the Interfaces blocks agree with each other.
- **No approval question.** Skip review-plan-loop's "Finish: ask for plan approval" step: approval comes in Phase 8, after compaction. Instead:

1. Write its report into **Review** as a new run (Run 1, Run 2, …): append it below earlier runs rather than overwriting them. Each run gets its own 5 rounds. Record the rounds run (N/5), the reviewer's model and agent ID (so a later re-review can reuse it), the final verdict, the findings table (id, severity, summary, action), unresolved Critical/Important findings and disagreements, and deferred Minor findings.
2. Status → `reviewed`.

If you are in plan mode and the reviewer needs to run tests to check a claim, it can't. Tell it to reason from the code instead.

## Phase 7: Compaction pause

The context is now full of exploration, grilling, designs and review rounds that the plan file has already captured. Stop and ask the user to compact before you present the plan.

1. Make sure the plan file is complete and its status is `reviewed`. Write any user preferences stated only in conversation into it (e.g. **Decisions**), since the `/compact` line won't carry them.
2. Send this message, with every placeholder filled in, and **end your turn**. Don't present the plan yet, and don't call ExitPlanMode. **In plan mode**, put the message's text first, then ask with AskUserQuestion: "I'll compact now" / "Skip compacting". On "I'll compact now", end the turn with one line asking the user to paste the command. On "Skip compacting", go on to Phase 8.

````markdown
The plan is written and has passed review-plan-loop (<N> rounds, <verdict>). Before I present it, please compact the conversation so the presentation and implementation start from a clean context. Paste this:

`/compact plan-work paused at Phase 8. Plan file <PLAN_PATH> is the source of truth (it records the reviewer's agent ID). Keep: its path, the original request, and whether we are in plan mode. Drop everything else. Then call the Skill tool with robbydf:plan-work (or plan-work) and resume at Phase 8.`

Then send: `continue plan-work`
````

Keep the `/compact` line short (under about 300 characters), on one line, in inline backticks rather than a fenced block, and put everything that matters in the plan file, not in the line. A long paste gets collapsed into an attachment, and then the slash command doesn't run because `/compact` is no longer the first thing in the message box.

If the user replies with anything other than compacting or continuing (a change request, a question), handle it. If it changes the plan, the status goes back to `reviewing` (see **Edits after review**): rerun Phase 6 with the reviewer whose ID **Review** records (a fresh one on the same model if it's gone), then return here.

If the user says to skip compacting, go on to Phase 8.

## Phase 8: Present and approve

1. **Gate.** Read the plan file. Present only if its status is `reviewed` and **Review** shows that the latest review-plan-loop run has a verdict of `APPROVED`, or lists the unresolved findings. Otherwise go back to Phase 6 first. Never present an unreviewed plan.
2. **Present** it:
   - **In plan mode:** call ExitPlanMode. It shows the plan file, and its dialog *is* the approval step, so skip step 3. Approved → status `approved`, then continue in whichever mode the user picked: implementation follows orchestrate-with-subagents. Rejected → treat the feedback as **Request changes** below.
   - **Otherwise:** write the summary as normal chat text, before the question, so it is fully visible and the **Delegation at a glance** table renders. Lead with any unresolved review findings or disagreements, then give the goal, the goals, non-goals and anti-goals, the chosen design in a line along with the alternatives it beat, the **Delegation at a glance** table as written, and the biggest risks. Then give the plan file path.
   - List the phases that were skipped, with the reason for each.
3. **Ask for approval** (outside plan mode; AskUserQuestion, or a plain question): "Approve plan" / "Request changes". The summary stays in chat. Don't put it in the `preview` fields: the dialog shows them in a small scrolling box that renders plain text, so the table is lost and the plan is hard to read. With AskUserQuestion, name the plan file path in the question text and keep any `preview` to a line or two (the review verdict, the number of unresolved findings, the plan file path), or omit it. Use `Approve plan (Recommended)` only if the latest review verdict is `APPROVED` with no unresolved findings.
   - **Approve:** status → `approved`. Stop here, unless the user asked you to go on and implement it. Implementation then follows orchestrate-with-subagents, wave by wave, using each task's Delegate line.
   - **Request changes:** edit the plan (the status goes back to `reviewing`), then rerun Phase 6 with the reviewer whose ID **Review** records. If it's gone, start a fresh one on the same model with the fix log. Then present again. There's no need to compact again unless the context has grown large.

## Status values

| `plan-work-status` | Meaning / resume at |
| --- | --- |
| `exploring` | Phase 1 |
| `grilling` | Phase 2 |
| `designing` | Phase 3 |
| `prototyping` | Phase 4 |
| `writing` | Phase 5 |
| `reviewing` | Phase 6 (restart the review loop) |
| `reviewed` | Phase 8 (Phase 7 is done once the user has compacted or skipped compacting) |
| `approved` | Done |

## Common mistakes

- Presenting the plan, or calling ExitPlanMode, before review-plan-loop has run on the current version of the plan.
- Letting review-plan-loop ask for approval before the compaction pause.
- Carrying on past Phase 7 in the same turn instead of stopping for the user to compact.
- Keeping decisions only in the conversation. Compaction will lose them; they belong in the plan file.
- Skipping design alternatives or the prototype without telling the user why.
- Implementing anything before the user approves.

---

_The plan template and Phase 5 are adapted from the `writing-plans` skill in [obra/superpowers](https://github.com/obra/superpowers) (MIT)._
