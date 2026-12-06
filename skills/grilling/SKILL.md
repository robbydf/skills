---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
---

# Grilling

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round.

**Ask with AskUserQuestion when you have it.** Put each frontier question in the tool as a multiple-choice question: 2-4 distinct options, your recommended answer first with "(Recommended)" appended to its label, and a one-line description per option saying what it implies. Users can always type their own answer via "Other", so don't add a catch-all option. Use `multiSelect` when the options aren't mutually exclusive; then mark every option you recommend with "(Recommended)" and keep them first. The tool takes at most 4 questions per call; if the frontier is bigger, send the first 4, then the rest in a follow-up call, and only recompute the frontier once the whole round is answered. Questions that are open-ended, with no sensible set of options, go in the text format below instead, written out before the tool call so the user sees them together. If a round had any text questions, end your turn once the tool returns, so the user can answer them, and only then recompute the frontier.

If AskUserQuestion isn't available, or in a client that can't show it, use the text format:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so accepting your recommended answer is a single click, or a plain "yes" in the text format.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, codebase, tools, docs), look it up rather than asking. If you can spawn sub-agents (e.g. the Agent tool with an Explore agent), dispatch one with a fresh context window so the lookup doesn't clutter the interview; otherwise look it up yourself. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the answer; ask the rest of the frontier now. The _decisions_ are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Do not act on it until the user confirms you have reached a shared understanding.

---

_Adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT)._
