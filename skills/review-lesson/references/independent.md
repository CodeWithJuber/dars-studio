# Independent reader adapter

Use [independent.mjs](independent.mjs) from an authorized Node host with fresh, isolated reader sessions. The module has no package dependencies. It supplies prompts and checks receipts. It cannot create sessions or attest that a host actually isolated them.

```js
import { prepareReaderJobs, reviewIndependent } from './independent.mjs';

const jobs = prepareReaderJobs(draft); // Preview only. No review has run.
const result = await reviewIndependent(draft, { host, verify, revise, timeoutMs: 45000 });
```

## Freeze the student packet

Supply a plain object with nonblank strings `id`, `objective`, `language`, `prior` and `text`, positive integer `revision`, optional string `figure` (released description) and `questions` containing exactly two strings in application, boundary order. Use an opaque lesson ID and the exact learner-facing wording. Extra draft properties are dropped. Missing or mistyped fields, repeated probes and simple verbatim copies throw before dispatch. The host must check semantic novelty, hidden answers and privacy in the allowed text fields.

Each job has `{role, system, user}`. All three user messages are byte-identical JSON. Only the system message describes the role and required [report](report.md). The beginner finds the first missing dependency and a return step. The intermediate reader tests transfer and a plausible error. The advanced reader examines scope, evidence and counterexamples.

## Wire a trusted host

Each callback may return a value or promise. The coordinator supplies `ctx.runId` for this round and `ctx.signal` for cancellation. Return **exactly** the indicated object fields. Receipts come from host metadata, outside generated content.

| Adapter | Responsibility and return value |
| --- | --- |
| `host.authorSessionId` | Opaque ID of the actual author session. All session IDs must be nonempty strings without whitespace. Keep them private. |
| `host.preflight(packet, ctx)` | Check only released learner material is present. Exclude author explanations, hints, keys, notes, histories and peer reports. Confirm each probe is genuinely unseen. Return `{runId, safeToShare: true, unseen: true}` only if these checks pass. |
| `host.openSession(role, ctx)` | Reserve a fresh context with no inherited conversation, memory, tools, uploaded files or shared scratch space. Return `{sessionId, fresh: true, isolated: true}`. All three IDs are checked before sending any lesson. |
| `host.runReader(job, ctx)` | Use only the reserved `ctx.sessionId`. Send just `job.system` and `job.user` as separate messages. Bind the actual completed call to its run and session. Return `{runId, sessionId, report}` with one parsed JSON report object. Reject failed or ambiguous responses, duplicate keys and multiple completions. |
| `verify(packet, reports, ctx)` | Outside the reader sessions, check facts, visuals and both answers from every reader against a separately established key. Record concrete evidence and dissent. Use a separate verifier session and bind its actual ID to the result. Return `{runId, verifierSessionId, verified, answersChecked, blocker, evidence}` with three booleans and a nonblank evidence string. A missing check means incomplete verification. Mark any unresolved material objection as a blocker. |
| `revise(packet, lastReview, ctx)` | Optional. Return a changed student packet with the same ID and revision incremented by exactly one. Change the teaching itself and replace both probes. Reuse of a prior probe in this review sequence fails even if a new session is available. Each retry repeats preflight and all three reviews in new sessions. |

The host must bind each ID and revision to one unchanged packet across invocations, track prior sessions, cancel pending operations on abort and release resources after use. Keep keys in the editor's private scope. Never forward metadata, reports or the complete result to a reader. A host that cannot satisfy these conditions must leave independent review pending.

## Interpret results

The result contains `status`, `reason`, sanitized `draft` and private `history`. Each round retains its packet, run ID, session states, valid reports, missing roles and any verification. Preserve these records according to the host's privacy settings.

- `REVIEW_PENDING` covers an unavailable host, failed clearance, missing or misbound reports, repeated IDs and copied reports.
- `VERIFICATION_PENDING` means a complete affirmative external check is missing.
- `REVISE` records a reader objection or editor blocker. Two unsuccessful repairs lead to `EDITOR_REQUIRED`.
- `EDITORIAL_READY` applies only to the tested revision after all three reports say READY and the editor confirms verification, checked answers and no blocker. It says nothing about human mastery.

One deadline covers all callbacks and retries (default 45 seconds, allowed range 1–600000 ms). Adapters must be asynchronous and honor cancellation. Synchronous work can block the Node event loop. Use host-level process deadlines where necessary.

In a checkout of the repository, run `node --test independent.test.mjs` in this directory. The release zips leave the tests out. Tests use simulated receipts and make no external calls. They establish coordinator behavior only.
