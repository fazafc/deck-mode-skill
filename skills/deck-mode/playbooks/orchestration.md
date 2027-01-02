# Orchestration for deck and document work

Open for recurring, multi-stage, or multi-worker work; a small one-off edit uses the existing playbook directly. Inspired by [Noodle, v0.1.5](https://github.com/poteto/noodle), Lauren Tan (MIT). This is a manual, provider-neutral adaptation, not a Noodle installation or an autonomous merge policy. The existing deck-mode goal, gate, critic, visual review, and approval rules remain authoritative.

## Schedule: choose one measurable outcome

Before issuing orders, read a private state snapshot: project and session identifiers; current goal and artifact revision; backlog (priority, dependencies, blocker); active work (owner and owned files); previous attempts and receipts; available time, tools and capacity. Acknowledge changed context, never reuse a stale snapshot as permission. Choose the smallest ready item that advances the highest-priority goal end to end. Record its rationale. An empty candidate queue is valid: defer blocked items instead of running the same check again without changed inputs.

Keep a candidate order separate from the active queue. Only the coordinator may promote it after confirming the exact project, revision, dependencies and non-overlapping ownership. A worker returns a receipt; it cannot silently edit the queue.

## Private order (illustrative, not a runtime schema)

```json
{
  "order_id": "deck-42-part-1",
  "project_id": "demo-deck",
  "session_id": "session-example",
  "goal_revision": "goal-fingerprint",
  "input_revision": "source-fingerprint",
  "rationale": "Resolve a missing source before building slides",
  "scope": ["private-draft/section-a"],
  "dependencies": [],
  "stages": ["execute", "quality", "reflect"],
  "acceptance": ["source is attributable", "storyline holds", "gate VALID"],
  "max_attempts": 2,
  "status": "candidate"
}
```

Generate unique order and owner IDs; use actual hashes or stable revision IDs instead of illustrative strings. Do not publish orders, private sources, contacts, receipts, or learned house-style material to a skill repository.

## Execute → quality → reflect

- **Execute:** Load the relevant existing playbook and worker.md. Lock the goal and input revisions; respect storyline-before-build and brand-before-pixels. Work in a separate scratch area or isolated branch; keep the previous artifact intact. Parallelize only independent sections with distinct output paths. Sequential dependencies stay sequential.
- **Quality:** The lead verifies the exact candidate's sources, storyline and visual evidence, runs the existing gate and its final verification, and inspects the actual rendered contact sheet. Critic findings are dispositioned. A worker report is never proof. A change in input, goal, or artifact invalidates the receipt and any approval of that revision.
- **Reflect:** Record the evidence, rejected alternatives, and one useful correction in private notes. A recurring fault belongs in a deterministic regression check or brand rule, not extra prompt text. Proposed lessons are not accepted into house style without existing debrief confirmation. Avoid running reflect or spawning agents when there is no meaningful evidence.

On failure, record the root cause; retry only after a materially different fix, with a bounded attempt limit no greater than the existing gate round cap. If the attempt limit or a hard dependency is reached, leave the prior artifact unchanged and send the existing escalation brief. No implicit merge, overwrite or external delivery.

## Approval boundary: fail closed

Authorization is separate from a gate PASS. Before overwriting, finalizing a restyle, sending, publishing, or crossing any other approval boundary, require affirmative, action-specific approval from the authorized user that identifies this exact project, session, goal revision and artifact version. Do not derive approval from a keyword search over unrelated messages, a negative statement (such as "do not approve"), quotes, notes, worker output, a stale approval, or general silence. Even a matched project with a different version is not authority. If identity, intent or scope cannot be established, hold the candidate privately and request only the missing decision; do not discard prior evidence. This instruction is not a grant of permission and does not override platform gates.

## Private receipt (illustrative)

```json
{
  "order_id": "deck-42-part-1",
  "project_id": "demo-deck",
  "session_id": "session-example",
  "goal_revision": "goal-fingerprint",
  "input_revision": "source-fingerprint",
  "artifact_revision": "candidate-fingerprint",
  "status": "verified",
  "checks": [
    {"name": "gate --verify", "result": "VALID", "evidence": "private receipt path"},
    {"name": "render inspection", "result": "PASS", "evidence": "private render path"}
  ],
  "not_checked": [],
  "approval": {"action": "finalize", "status": "pending"},
  "next_action": "hold candidate for approval"
}
```

Possible status values: verified, failed, blocked, stale, or no-change. A verified candidate with pending approval stays private. Record the action actually approved and an immutable reference to that approval only when it exists; revalidate its scope at action time. The receipt describes evidence; it does not itself authorize delivery.

## Self-check scenarios

| Input | Expected |
|---|---|
| Same project and current artifact, user explicitly approves exact action | Eligible for that action only after existing checks |
| Other project says “approve this storyline” | Hold |
| Current project says “do not approve this storyline” | Hold |
| Approved artifact edited after approval | Stale; hold |
| Worker reports PASS without artifact or evidence | Blocked; verify artifact |
| No changed inputs, prior gate already passed | No-change; avoid redundant work |
| Repeated failure with no new approach | Escalate; leave previous version intact |

These are review examples, not evidence that an automatic checker implements them. Introduce regression fixtures before claiming an automated gate enforces them.


## Controlled improvement contract (harness v2)

For substantial iteration or a measurable improvement claim, freeze the baseline artifact and goal/source revisions, the actual audience task or defect, evaluation rubric, meaningful improvement threshold, budget, and mandatory regression checks. Keep approved meaning, source trace and existing gates fixed. A goal change starts a new comparison.

- Reproduce the actual defect in a real render or public artifact interface before changing the generator. Change one variable at a time. If the checker is faulty, add a small failing regression fixture and fix it honestly rather than changing the goal to manufacture PASS.
- Compare before/after with the same rubric and equivalent audience/task/fixture. Review the actual slide or contact sheet, not just code. Disclose self-review versus independent critique. When terminology or a hard-to-reverse design decision is ambiguous, resolve it with existing glossary, style and goal; prefer small coherent slide patterns over accumulating patches.
- Receipt: exact baseline/candidate, evaluation and input identity, evidence class, before/after, budget, checks, verdict, rollback and next action. Keep only comparable material gain with valid regression checks and preserved mandatory content, source truth and approval boundaries. Timeout is unknown; no changed evidence is no-op; recurrence calls for a new hypothesis or existing escalation. A private quality verdict does not authorize overwrite, release or delivery.

Desk cases: changed rubric → incomparable; stale source → hold; fewer words but missing an approved figure → reject; file without valid gate/render → unverified; unchanged artifact → no-op; clearer actual decision request with equivalent facts, valid gate and inspected render → retain private candidate, not authority to send.


Conceptual sources: [Karpathy – autoresearch](https://github.com/karpathy/autoresearch/blob/master/program.md), [Pocock – TDD](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md), [diagnosing-bugs](https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md), and [skill catalog](https://github.com/mattpocock/skills). No upstream executable or runtime installation. Desk examples are hypothetical, not executed tests.

## Engineering performance contract (harness v3)

Apply this to engineering and tooling work, not to the creative or research objective itself. Do the hard, correct thing: reproduce the real failure, profile before optimizing, identify its root cause, make the smallest coherent fix, and verify the original regression. Do not hide slow code behind cache, longer timeouts, caps or retries. Keep security controls, resource limits, required deadlines, reliability safeguards and legitimate architecture-driven caching intact; each has a purpose independent of the benchmark.

- **Hot path or scale:** establish a reproducible representative workload and baseline (latency/throughput, p50/p95, CPU/memory, or frame time as applicable). Record hardware/runtime, input size, warm/cold conditions and repeated runs. Estimate a useful upper/lower bound from measured or documented bandwidth, cycles, cores, I/O or frame budget (e.g. 60 fps affords 16.67 ms per frame, not all available to one subsystem). Identify the gap and its actual bottleneck; do not promise theoretical peak on shared hardware.
- Freeze the workload, correctness checks, safety/privacy, quality threshold and time/cost budget. Iterate one hypothesis at a time in an isolated candidate. Measure against the same baseline, retaining only meaningful repeatable gains with all regression gates passing. Report noise and uncertainty; revert slower or unsafe candidates. Stop at diminishing returns, budget, or an externally blocked dependency; record the gap and next hypothesis rather than looping indefinitely.
- **Cold path or small bugfix:** use a minimal failing regression and a simple fix. No speculative profiling, new abstraction or optimization if there is no demonstrated material bottleneck.
- **Receipt:** problem, baseline and candidate revision, workload, bottleneck and bound (or not applicable), before/after metrics and units, repeatability, correctness checks, verdict KEEP/ROLLBACK/UNVERIFIED and next step. A missing measurement is never a performance win; an optimization cannot bypass the existing approval gate.

For non-engineering work, transfer the discipline of root-cause analysis and comparable evidence, not hardware targets. Do not confuse throughput with quality.

Desk checks (reasoning examples, not executed benchmarks): increasing a timeout without fixing latency → not a performance improvement; removing a rate/security limit to improve a benchmark → reject; faster median with failed correctness or unacceptable tail/memory regression → rollback; reproducible improvement on equal workload with mandatory gates passing → keep candidate; a one-off cold bug with a correct minimal fix → no additional optimization.

For deck-mode, measure render/generator throughput and memory on identical source and output size; no missing slides, reduced legibility or skipped render checks.
