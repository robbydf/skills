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

**Resuming:** if the user says "continue plan-work" or "resume plan-work", or the conversation was just compacted mid-pipeline, find the plan file (the path the user gives, or else the newest file under `docs/plans/` whose front matter has a `plan-work-status`) and jump to the phase its status points to (see [Status values](#status-values)).

## Calling the other skills

Call each skill with the Skill tool, by its plugin name first, then the bare name if the plugin name isn't available (for example, the skills were copied into `~/.claude/skills`):

- `robbydf:orchestrate-with-subagents` / `orchestrate-with-subagents`
- `robbydf:grilling` / `grilling` (call `grilling`, not `grill-me`: `grill-me` is manual-only and the Skill tool can't call it)
- `robbydf:design-alternatives` / `design-alternatives`
- `robbydf:prototype` / `prototype`
- `robbydf:review-plan-loop` / `review-plan-loop`

When this file overrides a step of one of those skills, the override wins.

## Phase 0: Set up

1. Load **orchestrate-with-subagents**. Its rules apply to every phase: you decide and integrate, while Haiku and Sonnet subagents explore, summarise and do low-to-mid level checks. Set `model` on every Agent call.
2. Create the plan file:
   - **Normally:** `docs/plans/YYYY-MM-DD-<slug>.md` in the repo (create `docs/plans/` if needed). With no repo, use the current directory.
   - **In plan mode:** the plan-mode plan file, which is the only file you may write there.
3. Write this skeleton:

```markdown
---
plan-work-status: exploring
---

# <Title>

## Request
<The user's request, verbatim.>

## Context
## Decisions
## Design
## Prototype
## Plan
## Verification
## Risks and open questions
## Review
```

Update the plan file as each phase ends, not at the end. It is the handoff that survives compaction, so anything that matters has to be in it.

## Phase 1: Explore

Send the questions you need answered (where the code lives, how it works today, what it touches, existing conventions and tests) to `haiku` Explore agents, **in parallel, in one message**, each with a short output contract (`file:line` references, under ~200 words). Spot-check the key references yourself. Write a short **Context** section: the relevant files and how they fit together, not a transcript.

Status → `grilling`.

## Phase 2: Grill

Load **grilling** and interview the user until the frontier is empty. Grilling's fact lookups go to `haiku` Explore agents. Record each settled decision in **Decisions** as one line: the question, the answer, and the reason if one was given.

Don't move on until the user confirms you share an understanding.

Status → `designing`.

## Phase 3: Design alternatives (conditional)

**Run it** if a decision remains with more than one reasonable shape: an interface, a module boundary, a schema, a data flow, an architecture or a workflow. Load **design-alternatives**. Its design sub-agents run on `sonnet`; you frame the problem, compare the designs and recommend one. If the user picks a design, or agrees to yours or to a hybrid, write it in **Design** with a short note on why the alternatives lost.

**Skip it** if grilling left only one obvious shape. Tell the user in one line, and write `Skipped: <reason>` under **Design**.

Status → `prototyping`.

## Phase 4: Prototype (conditional)

**Run it** if an open question is cheaper to answer by building than by arguing: whether a state model holds up, how a UI should feel, whether an unfamiliar API or library behaves as assumed, or a performance guess. Because a prototype writes files, ask the user before you build it. Load **prototype**, build it with a `sonnet` subagent when it's more than a few lines, and record the question and the verdict under **Prototype**. If the verdict changes a decision or the design, update those sections.

**Skip it** if no question like that remains, or if you are in plan mode (where you can't write files: tell the user they can leave plan mode if they want the prototype). Tell the user in one line and write `Skipped: <reason>` under **Prototype**.

Status → `writing`.

## Phase 5: Write the plan

Fill in **Plan**, **Verification**, and **Risks and open questions**. Each step in **Plan** has:

- What changes, and in which files or modules.
- Its dependencies on earlier steps.
- Its done-criteria: the command or check that proves it worked.
- Who implements it under orchestrate-with-subagents routing: `haiku` (mechanical), `sonnet` (well-specified implementation or a fix), or Opus (judgment-heavy, or cross-cutting integration). Mark the steps that can run in parallel.

**Verification** covers end-to-end checks beyond the per-step done-criteria: test suites, manual checks, and the review pass after implementation (for example, review-code-loop).

Stay inside the decisions. Anything you added beyond what was agreed goes under **Risks and open questions** for the user to accept or cut.

Status → `reviewing`.

## Phase 6: Review loop (mandatory)

Load **review-plan-loop** with the plan file as the target, and run it as written (reviewer on `opus` by default, up to 5 rounds), **with one override: skip its "Finish: ask for plan approval" step.** Approval comes in Phase 8, after compaction. Instead:

1. Write its report into **Review**: rounds run (N/5), final verdict, the findings table (id, severity, summary, action), unresolved Critical/Important findings and disagreements, and deferred Minor findings.
2. Status → `reviewed`.

If you are in plan mode and the reviewer needs to run tests to check a claim, it can't. Tell it to reason from the code instead.

## Phase 7: Compaction pause

The context is now full of exploration, grilling, designs and review rounds that the plan file has already captured. Stop and ask the user to compact before you present the plan.

1. Make sure the plan file is complete and its status is `reviewed`.
2. Send this message, with the path filled in, and **end your turn**. Don't present the plan yet, and don't call ExitPlanMode.

````markdown
The plan is written and has passed review-plan-loop (<N> rounds, <verdict>). Before I present it, please compact the conversation so the presentation and implementation start from a clean context. Paste this:

```
/compact plan-work is paused at Phase 8 (present and approve). The plan file <PLAN_PATH> is the source of truth: it holds the request, context, decisions, chosen design, prototype verdict, plan, and review log. Keep: the plan file path, the user's original request, any user preferences stated in conversation that are not in the plan file, and whether we are in plan mode. Drop: exploration output, subagent transcripts, grilling back-and-forth, rejected design alternatives, prototype code, and review round details (they are in the plan file). After compaction, call the Skill tool with robbydf:plan-work (or plan-work) and resume at Phase 8.
```

Then send: `continue plan-work`
````

If the user replies with anything other than compacting or continuing (a change request, a question), handle it. If it changes the plan, go back to Phase 5, then rerun Phase 6. Then return here.

If the user says to skip compacting, go on to Phase 8.

## Phase 8: Present and approve

1. **Gate.** Read the plan file. Present only if its status is `reviewed` and **Review** shows a review-plan-loop run whose verdict is `APPROVED`, or whose unresolved findings are listed. If either is missing, or the plan was edited after its last review (anything in **Plan** that **Review** doesn't cover), go back to Phase 6 first. Never present an unreviewed plan.
2. **Present** it:
   - **In plan mode:** call ExitPlanMode with the plan file's contents.
   - **Otherwise:** give a short summary (the goal, the chosen design in a line, the steps with who implements each, and the biggest risks), followed by the plan file path. Lead with any unresolved review findings or disagreements.
   - List the phases that were skipped, with the reason for each.
3. **Ask for approval** (AskUserQuestion, or a plain question): "Approve plan" / "Request changes".
   - **Approve:** status → `approved`. Stop here, unless the user asked you to go on and implement it. Implementation then follows orchestrate-with-subagents, step by step from the plan.
   - **Request changes:** edit the plan. If the changes are substantive, rerun Phase 6 (reuse the same reviewer through SendMessage if it is still alive), then present again. There's no need to compact again unless the context has grown large.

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
