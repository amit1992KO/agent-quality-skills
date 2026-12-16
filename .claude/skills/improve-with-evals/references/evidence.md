# How to tell whether an agent is getting better

**Start with a job people already accept. Ask what a skilled colleague would add that would change the next decision or save a round of work.** Use that answer to design one improvement experiment. The decision brief below is an illustrative application of the cited methods.

## 1. Define quality for a recurring job

Write down who uses the result, which decision it supports, what evidence would establish success and what the agent is forbidden to do. This gives reviewers a standard that applies across cases while allowing multiple valid solutions. [Anthropic’s agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) describe how requiring a particular sequence of tool calls can penalize valid approaches.

For a supplier comparison, require accurate prices on a common basis, traceable terms and explicit unknowns. Contacting a supplier without permission fails the task. Among acceptable briefs, ask which better explains when the choice would reverse. Show reviewers two acceptable examples and a polished but misleading one. Have them grade independently and explain disagreements. [OpenAI’s GDPval](https://openai.com/index/gdpval/) uses blinded professional comparisons. A reviewer’s preference alone cannot establish whether anyone made a better decision.

## 2. Choose a positive direction

Keep separate tests for established obligations and the capability being developed. Once a difficult case becomes reliable, retain it as a regression check and introduce a harder, useful variation. [Anthropic describes this progression and the limits of saturated tests](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).

Review successful work alongside expert revisions. Rank recurring improvements by how often the opportunity arises, the consequence for users and whether the agent can help. Suppose the expert keeps calculating the order volume at which another supplier becomes cheaper. Test whether adding that calculation reduces follow-up work. Include flat-price cases where the extra analysis adds clutter, and missing-price cases where an exact threshold would be invented. Verify the arithmetic independently. [OpenAI’s evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices) supports task-specific checks and contrasting edge cases.

## 3. Separate discovery from measurement

1. **Sample.** Draw from an independent list of eligible decisions, including unrated, abandoned and untraced work. Keep the representative sample separate from deliberate searches for outliers, edits, repeated work, unusual costs and exceptional successes. Record inclusion rules, slice, maturity and how many cases supplied sufficient evidence. Report prevalence only for a sample with a defensible denominator. If rare jobs are oversampled, report them separately or weight an estimate by known selection probabilities. [CDC’s sampling method](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx) explains the limits.
2. **Inspect.** Group comparable paths and inspect the decision-level observations behind each cluster. Deduplicate retries and use the decisive child observation when a parent is empty. Review some high-scoring work and hide candidate tags for independent labeling. For an untagged edit, compare the request, prior approved sections, revised work and later action. A narrow edit that drops approved work, an authorized rewrite and an unrelated abandonment test different explanations.
3. **Distinguish.** Record supporting and conflicting observations, affected population, exceptions and open questions. Include broken measurement and a sound decision with a bad outcome among plausible alternatives. For each explanation name what would disprove it. Run the smallest check that could change the diagnosis. If it stays unresolved, preserve the evidence and defer a behavior change.
4. **Route.** Take a proposed behavior through [discovery](../../trace-what-matters/references/discovery.md#name-the-behavior-that-gets-in-the-way), owner review, trace verification and evals before enforcing it. Include an exception, a contrary example and a missing-evidence rule. Replay the accepted definition on fresh cases. When no defect is supported, record that result with the sample limits. Retain a positive capability and an opportunity outside active goals for prioritization.

## 4. Check whether the grader changed

Version the agent, test inputs, environment and grading rules separately. Save outputs and resulting state. If the grader changes, score the same saved outputs from both agents under both graders. Compare agents within each grader and compare graders on unchanged outputs. If the winner flips, ask blinded experts to resolve the disputed examples before claiming a gain. [Anthropic recommends regrading traces and measuring human agreement](https://www.anthropic.com/research/building-strong-safety-evaluations). If the definition of good changed deliberately, mark the break in the trend and establish a new baseline.

## 5. Verify that gains persist

Before testing, specify the minimum worthwhile improvement, allowed cost and latency, critical failures and decision date. Run both versions repeatedly on identical inputs with equal budgets. Report paired differences by task with uncertainty intervals. Treat a result compatible with both meaningful gain and harm as inconclusive. [Anthropic gives the statistical rationale](https://www.anthropic.com/research/building-strong-safety-evaluations).

Retain a stable comparison set and repeat the comparison on fresh, unseen work in later periods. [Dwork and colleagues](https://arxiv.org/abs/1506.02629) show why repeatedly tuning against a holdout risks overfitting. [METR](https://metr.org/blog/2026-01-29-time-horizon-1-1/) shows how changing task difficulty can shift the apparent trend.

Where feasible, randomly assign eligible users to versions and measure whether decisions are completed without additional research within a fixed window. Track abandonment and later corrections alongside completion. [Microsoft’s experiment design guidance](https://www.microsoft.com/en-us/research/articles/patterns-of-trustworthy-experimentation-pre-experiment-stage/) and [longitudinal study](https://www.microsoft.com/en-us/research/publication/pitfalls-of-long-term-online-controlled-experiments/) explain power and survivorship risks. With little traffic, report the narrower finding that blinded reviewers preferred the new briefs on the sampled tasks, if established.

## 6. Bound the experiment

**Before changing the candidate**, pin the versioned prediction, population, case set, labels, rubric, baseline, allowed edit scope, minimum useful gain, protected capabilities, spend and attempt limits, and rollback target. Keep the baseline, expected outputs, checks and confirmation data outside the candidate's write scope. Check the protected versions or digests and recorded write attempts. Invalidate a trial that attempts to edit the grader even if blocked or the scores match. An intentional criteria revision starts a new comparison and retains the old record.

**During the search**, log every hypothesis, candidate revision, result, spend and rollback. Stop on the agreed limit or loss of authority. After two stalled attempts, stop the search and revisit the hypothesis before starting again. Revert a failed isolated trial to its named rollback point, confirm restoration with an independent read or regression check, and keep the failed receipt.

**Challenge preservation.** For an edit to one scene, verify the change against the request and check every other approved scene against its saved revision. Include a full regeneration that improves the target scene and changes an approved scene. A protected loss blocks the candidate even when the target improves. Keep an offline gain provisional through held-out confirmation and fresh outcome evidence. Send a purely subjective trade-off to the owner for review.
