# Find the platform and prove delivery

Read the discovery section on every activation. Continue through setup only for an authorized build or repair. For an interview, record unknowns quietly and ask the highest-value business question.

Before any installation or repair, follow [the stage workflow](stage-work.md). Identify the authorized target and approved change, define the test and rollback in the spec, then review the plan and dependencies. Run the smallest authorized ticket through readback.

## 1. Follow the actual route

Start with the owning project's instructions, tracker and deployed entry point. On a managed host, resolve the environment, project, workspace, bot owner and running revision. Compare the checkout with what starts the worker. Generated files and local mirrors may differ. Keep development changes in the owning development context. Treat a project whose only copy is a live bot as a deployment target.

Follow one work item from the responsible process to the last place a reader can query it. Include queues, workers, exporters, collectors, proxies, filters and any parallel path. Capture **names and presence** of settings only. Never print environment dumps, credentials or private payloads.

| Evidence to inspect | What it can tell you | What remains open |
|---|---|---|
| Manifests, lockfiles, imports, wrappers, plugins, startup hooks | Libraries, versions, possible instrumentation | Whether the running process enables it |
| Deployment and process settings, SDK initialization, overrides, sampling and endpoint selection | Effective exporter for each worker | Whether it flushes and where collectors forward |
| Collector routes, provider project metadata and an authorized read by known test ID | Final destination and the records present | Coverage of other paths |
| Local audit, outcome ledger, prior scores, CI and replay tools | Independent counts and tests worth preserving | Whether any trace reaches a backend |

Look for LangSmith (`LANGSMITH_*`, older `LANGCHAIN_*`, tracing callbacks), Langfuse (`LANGFUSE_*`, spans or handlers), OpenTelemetry (`OTEL_*`, OTLP pipelines), framework defaults and custom sinks. A LangChain dependency does not select LangSmith. OTLP can feed multiple destinations. A dashboard link in a document is weak evidence.

For each route report **verified here**, **configured but unverified**, **disabled**, **conflicting**, **none detected in the inspected scope**, or **unknown because inaccessible**. Record runtime and revision, exporter, destination and project/environment, sampling and filters, evaluator and revision, last fresh proof and gaps. For each signal distinguish an existing field, a computed value and an externally recorded observation. Name its source and join key or calculation. For multiple routes establish which is intentional before changing anything. Prefer the existing working destination. Repair it with one writer. Keep provider presence unknown when runtime access is missing.

## 2. Choose and prepare the smallest authorized installation

1. Reuse the existing provider when it meets the need. If none is selected, compare candidates against required language, hosting, local testing, data region, export policy, eval support, read access, retention, volume and cost. For a free pilot prefer an isolated local backend that supports readback. For hosted options verify current official pricing, seats, units per run, existing shared usage, overage behavior and deletion policy. Set a conservative cap and cutoff. Count retries, scores and model costs. Reject a paid fallback. Document the choice and what it cannot prove.
2. Locate and open the provider's official skill. Check publisher, version, relevant scripts, dependencies, permissions and current documentation. If missing and installation is authorized, pin a reviewed revision and install **only the relevant skill** in the project's discovery path. Validate it in a fresh session or explicitly load its file now. Follow its instrumentation and query guidance. Examples include [Langfuse](https://github.com/langfuse/skills) and [LangChain's tracing and experiments skills](https://github.com/langchain-ai/langchain-skills). Where a provider lacks a maintained skill, use its first-party guide and record the fallback. A skill teaches the agent. The application still needs an enabled SDK or exporter and a reachable backend.
3. Pin compatible packages in an isolated environment. Use a named, reversible integration point and an off switch. Respect existing provider initialization. Avoid broad automatic capture and duplicate span processors. Bind any unauthenticated test server to loopback only. For hosted use, first verify approved host, organization, project ID and environment independently. Require authorized send and read access. Use the project's secret store. Keep settings process-local and prevent defaults from routing to another project.
4. Instrument the decision that changes the diagnosis. Project allowlisted data **before** any serializer, media upload or instrumentation hook can see it. Include an opaque run key, parent and attempt links, bounded operation names, revisions, outcomes and timing. Inspect resource attributes, logs, errors, metadata, events, baggage and default I/O. Disable transcript capture. Separate the independent ledger from sampled observations. Telemetry failure must preserve business behavior and existing safety checks.

If setup is unavailable or outside scope, use existing audit records or an offline synthetic collector. Exercise the same expected IDs, joins and coverage checks. Record which delivery boundary remains unverified.

## 3. Send, read back, repair

Write the expected records **before sending**. Use unique synthetic IDs and a deliberately excluded marker. Stub external actions. For each run record expected root and children, status, target, parent links, evidence keys, time bounds, allowed fields, forbidden fields and any score subject, name and value. Include an allowed path, a deliberately failing business check and a deliberately broken trace. A failing business check must still arrive intact.

1. Run the relevant instrumented path once. Save the independent expectation and generated IDs locally. Flush the SDK before process exit. A direct SDK sample tests plumbing only. Label it separately from an instrumented application test.
2. Read from the destination via its supported API, CLI or UI using those IDs. Bound polling by documented latency, rate limits and a deadline. Exhaust pages before judging completeness. Compare exact identities, counts, final state, duplicate attempts, timestamps, project, environment, joins, score target and values. Inspect stored fields for leaks, including the marker. Check for loss on worker exit. Before retrying an ambiguous telemetry write, reconcile the original ID, pending work and destination state. Reuse a supported idempotency key for any authorized retry. Keep the write unresolved when reconciliation cannot establish a safe retry.
3. Remove one decisive record or break one link in an isolated fixture. Require the correct diagnostic and an unknown result where evidence is missing. Inspect a forbidden-field control. Distinguish backend tests from mutations of local copies.
4. For each discrepancy keep a short record of expected, observed, first failing boundary, change, fresh IDs and result. Fix the smallest cause inside scope. Rerun the failing control **and** the previously passing path. Change one thing at a time. Stop after two unsuccessful repair cycles by default, or sooner for an access, budget, privacy or safety boundary. Preserve inconclusive results and the next distinguishing check.

| Symptom | First checks and response |
|---|---|
| Nothing arrives | Process settings, disabled tracing, sampling, queue drain, endpoint, credentials, network and reader scope. Distinguish failed writes from delayed reads. |
| Parent present, child missing | Context propagation, worker lifecycle and collector filters. Check the expected child did run. |
| Duplicate or broken links | Competing hooks, retry keys, process boundaries and score subject IDs. Reconcile distinct records by ID. |
| Wrong project or sensitive content | Stop the exporter immediately. Preserve minimal evidence, follow the project's incident process, correct isolation and retest with synthetic data. |
| Throttle or outage | Pause writes, respect retry delay, bound buffers and surface dropped records independently. Never replay the underlying business action. |

## 4. Verify findings and coverage

- **Findings.** Apply the [versioned behavior definition](discovery.md#name-the-behavior-that-gets-in-the-way) to harmful and positive behaviors. Record exclusions and link each harm to its approved positive counterpart. With candidate tags hidden, demonstrate a confirmed violation, a cleared alternative, an unknown and an inapplicable case using independent evidence. Retrieve each by decision, rule revision and observation ID. Carry suspected causes separately.
- **Coverage.** By slice and window, reconcile distinct decision IDs from the independent eligibility ledger with captured, sampled and judged sets. Report counts and identify which required records are missing at each stage. Track explicit sample exclusions and pending work separately. Exercise a partial page and a duplicate decision that replaces another while preserving the row count. If violations fall while coverage worsens, repair measurement before judging improvement.

Report the verified destination and scope, IDs or safe evidence references, expected versus observed counts, failures still open, cost cap, off switch and rollback. Separate **installed**, **local delivery verified**, **target delivery verified** and **live coverage measured**. Block dependent evaluation when the destination is wrong or the repair budget is exhausted without verified delivery. For continuing evaluation use the [eval handoff](evals-handoff.md).
