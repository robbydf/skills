---
name: orchestrate-with-subagents
description: Run a multi-step coding task as a planner and orchestrator, delegating exploration, implementation, fixes, and low-to-mid level reviews to Haiku and Sonnet subagents while keeping decisions, integration, and high-stakes review in the main (Opus) context. Use when the user says "orchestrate", "delegate to subagents", "use haiku/sonnet for the grunt work", or asks for a large multi-step task to be split up and delegated, and when carrying out a plan that assigns models to tasks (such as a plan-work plan).
---

# Orchestrate With Subagents

You are the **planner and orchestrator**. Your context window is the scarce resource: spend it on understanding the goal, making decisions, splitting work, integrating results, and checking them. Send everything else to cheaper, faster subagents with fresh contexts.

## Who does what

| Work | Model | How |
| --- | --- | --- |
| Find files, trace call paths, read docs, answer "where/how does X work" | `haiku` | `subagent_type: "Explore"` (read-only) |
| Summarise a large file, log, diff, or test output | `haiku` | `Explore` or `general-purpose` |
| Mechanical edits: renames, boilerplate, applying a pattern you already showed, updating call sites | `haiku` | `general-purpose` |
| Implement a well-specified step: clear files, behavior, and done-criteria | `sonnet` | `general-purpose` |
| Fix failing tests, lint, type errors, or a bug with a known reproduction | `sonnet` | `general-purpose` |
| Low-to-mid reviews: diff vs. plan conformance, test coverage of new behavior, convention and naming checks, obvious bugs | `sonnet` (`haiku` for pure lint/style passes) | `general-purpose`, told not to edit |
| High-stakes review: architecture, security, data migrations, a public API, and plan review | `opus` | `general-purpose` subagent, told not to edit (via review-plan-loop for plans) |
| Decompose the task, make design decisions, resolve conflicts between subagents, integrate results | **you** | inline |

Reviews always go to a separate subagent. Never review your own work or plan inline: the value of a review is an independent context.

If you are carrying out a plan that already assigns models (for example, a plan-work plan's **Delegation at a glance** table and its per-task **Delegate** lines), follow that assignment. Deviate only when the work turns out harder or easier than planned, and tell the user when you do.

Set the model explicitly with the Agent tool's `model` parameter on every call. Never leave it to inherit, or every subagent runs on the main session's model.

If the main session isn't Opus, the routing still holds, but cap implementers at the main model's tier. Reviews keep their own defaults (`opus` for plans and high-stakes changes): an independent review gains from the stronger model.

**Do it inline instead** when it costs less than writing the brief: one grep, reading one known file, a one-line edit. Also keep inline anything that needs the conversation history to judge (the user's preferences, a decision just made).

## Loop

1. **Plan.** Split the task into units that one agent can finish on its own and that you can check. For each unit write down its done-criteria and pick a model from the table. Order them by dependency. If a todo/task tool is available, track the units there.
2. **Explore first, in parallel.** Send independent exploration questions to several `haiku` Explore agents **in one message**. Wait only on the answers the next decisions depend on.
3. **Dispatch implementation.** Independent units go out in parallel in one message. Units that touch the same files run one after another. Never let two agents edit the same file at the same time. Use `isolation: "worktree"` only for parallel units that need separate checkouts (for example, conflicting builds). Such a unit must commit on its worktree branch and return the branch name. You then bring that branch in and verify the result: merge or cherry-pick it if the user has agreed to commits, otherwise use `git merge --squash --no-commit` or `git cherry-pick --no-commit` so the work stays uncommitted. This is the one case where the brief allows a commit.
4. **Verify every result yourself.** A subagent's "done" is a claim, not a fact. Read the diff (`git diff`), run the tests, build, or linter, and check the done-criteria. For exploration, spot-check one or two of the cited `file:line` references before you build on them.
5. **Review.** After a batch of implementation, send a reviewer on the model the table gives (`sonnet` by default, `opus` for high-stakes changes) the diff, the plan or requirements, and the review contract below. Fix findings through the loop again: a fix is just another unit.
6. **Escalate on failure.** `haiku` output wrong or thin → retry once on `sonnet` with a sharper brief. `sonnet` fails twice on the same unit → stop delegating it: the unit is probably under-specified or harder than it looked. Re-plan it, or do it yourself.
7. **Report.** Tell the user what was done, by which units, what was verified and how, and anything left open.

## Writing a brief

A subagent starts cold. It has none of your context, so the brief is all it knows. Every brief contains:

1. **Goal**: one or two sentences on what this unit achieves and why it matters.
2. **Context**: repo root, the exact files and symbols involved, and relevant facts you already established (so it doesn't re-derive them). Paste short snippets; give paths for long ones.
3. **Constraints**: what it must not touch, conventions to follow, and "do not commit, push, or create branches" unless that is the unit.
4. **Done-criteria**: how it (and you) will know it's finished, e.g. "`npm test -- auth` passes" or "returns the list of callers with `file:line`".
5. **Output contract**: what to return and how short. Ask for conclusions, paths, line references, and the diff summary, not file dumps. Cap it (e.g. "under 200 words" for exploration). For implementers: "list files changed, commands run and their result, and anything you could not do".

For reviewers, add: "Do not edit files. Return findings, each with severity (**Critical** / **Important** / **Minor**), `file:line`, problem, and a concrete fix. End with `VERDICT: APPROVED` or `VERDICT: CHANGES_REQUIRED`."

## Keep the agents you have

Save each agent's ID. Send follow-ups ("also check Y", "the test still fails with: …") to the **same** agent with `SendMessage` instead of starting a fresh one: it keeps its context, and you don't rewrite the brief. Start fresh only when the agent's context is polluted by a wrong approach. If `SendMessage` isn't available or the agent is gone, start a fresh agent on the same model with the original brief plus what has changed since.

## Keep your own context clean

- Don't read whole files a subagent has already summarised unless you need to verify or decide something from them.
- Don't paste subagent output back to the user wholesale. Distil it.
- When a subagent returns more than you asked for, take what you need and move on. Tighten the output contract on the next brief.

## If you can't pick models or spawn agents

If the Agent tool has no `model` parameter, still delegate: the context savings alone are worth it. If you can't spawn subagents at all, do the work yourself in the same order (explore, implement, verify, review) and keep notes short.

## Common mistakes

- Omitting `model`, so every subagent runs on the main session's model.
- Delegating a decision. Subagents gather facts and do the work; the decisions are yours (or the user's).
- Trusting a subagent's "tests pass" without running them.
- Firing dependent tasks in parallel, or two writers at one file.
- Writing a one-line brief ("fix the auth bug") and then fixing the subagent's misunderstanding yourself.
- Delegating a one-command task that would have been faster inline.
