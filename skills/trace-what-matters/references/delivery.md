# Find the platform and prove delivery

Read section 1 every time. The rest applies when someone asked you to set up or repair tracing.

## 1. Follow the actual route

Start from what really runs: the deployed entry point, its revision and its settings. The code in the checkout may differ. Then follow queues, workers, exporters, collectors and filters to the place someone reads.

| Evidence | What it tells you | What stays open |
| --- | --- | --- |
| Dependencies, imports, wrappers | Which tools could be in use | Whether they're switched on |
| Process settings, SDK setup, sampling | Where each worker tries to send | Whether it arrives |
| Collector rules, project settings, a read by a known test ID | What did arrive | Other routes |
| Job history, audit tables, delivery receipts | How much work there should be | Why something is missing |

Look for LangSmith (`LANGSMITH_*`, older `LANGCHAIN_*`), Langfuse (`LANGFUSE_*`), OpenTelemetry (`OTEL_*`) and custom logs. List names only. Installing LangChain doesn't mean LangSmith is used, and OpenTelemetry can send to several places.

Report each route as **verified**, **configured but unverified**, **off**, **conflicting**, **none found here** or **no access**.

## 2. Set up the smallest thing that works

1. Keep a working platform. If there is none, compare options on hosting, data location, who can read it, how long it's kept and price at the expected volume. Prefer a local one for a trial. The owner chooses.
2. Follow the provider's official guide for the installed version. Pin versions.
3. Add one off switch and one place that sends. Two exporters create duplicates.
4. Choose the allowed fields **before** anything is serialized. Default settings often capture whole prompts, tool arguments and errors.
5. A failure to send must never stop the agent's real work or skip a safety check.

## 3. Send, read back, repair

Write down what should arrive before sending it: IDs, parents, final state, scores and a planted private marker that must **not** arrive. Use invented data and stand-ins for real actions.

1. Run the real code path once. A sample sent straight from the SDK proves only that the SDK works.
2. Flush before the process exits. Read back by ID from the destination, through every page, until a fixed deadline.
3. Compare the lists in both directions. Look for missing, duplicate and misplaced records.
4. Break one link on purpose and confirm your check notices.
5. Fix the first thing that differs, then repeat with fresh IDs. After two failed repairs, stop and report what you know.

| Symptom | Look at first |
| --- | --- |
| Nothing arrives | Is tracing on? Sampling, flush, endpoint, network, and whether you're reading the right project |
| Parent without children | Context lost between processes, worker exits early, a filter. Did the child run at all? |
| Duplicates | Two exporters, or a retry with a new ID |
| Wrong project or private data | Stop sending now. Tell the owner. Fix it, then retest with invented data. |
| Throttled | Pause, respect the delay, count what was dropped. Never repeat the real action to get a trace. |

## 4. Count what's covered

Compare the traces with an independent list of the work, such as orders or job history. Report how many were due, recorded, judged and unknown. If problems fall while coverage falls too, repair the recording before celebrating.

Finish by reporting separately: installed, proven locally, proven at the destination, and share of live work covered.
