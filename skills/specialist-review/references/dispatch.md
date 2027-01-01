# Dispatch and evidence contract

Use [roles.json](roles.json) for the briefs and [specialists.mjs](../scripts/specialists.mjs) on hosts with Node 20 or later. The three original readers and independent fact verification remain separate. No packages, credentials or network access are needed to prepare assignments or run synthetic tests.

## Freeze a concept and its returns

See the [illustrative packet](example.json). Its date is a fixed fixture. Replace every field with actual learner-facing material and the date for the assignment.

- Use exactly the fields shown. The eight shared reader fields are id, revision, language, objective, prior, text, figure and questions. Use an opaque id and positive integer revision. The two new questions require reconstruction of a difficult step and a change that could invalidate a memorized rule.
- Add scope, routes including exact interrupted questions, and sources with visible locators, dates, versions or explicit gaps. These are nonempty strings. Set asOf to the user's historical cutoff or today's date in the learner's context, formatted YYYY-MM-DD. A future cutoff cannot license future findings. Track access dates separately.
- Set quran=true for the Quran-informed design review, which is on by default and [announced to the user](../../review-lesson/references/tiers.md#the-quran-informed-design-review). Set it to false on opt-out or a different requested frame. Never infer beliefs. The flag stays in the packet and in any course file you save, so share the finished lesson instead of those files if the choice is private. Include an accessible description in figure. For a diagram include the exact render's digest in figure. A trusted host may present that same cleared visual directly with the assignment. Verify that the bytes match. Leave render-specific review pending when no render was seen.
- Remove grading hints, learner identity, author explanations, hidden keys and peer feedback. Worked teaching examples remain visible. The helper rejects extra fields, duplicated probes, simple verbatim reuse and some leak labels. A coordinator must still inspect every field, image and implicit hint. Reject duplicate JSON keys before ingestion.

## Manual dispatch

From the specialist-review directory run the following with a fresh output directory.

```sh
node scripts/specialists.mjs prepare references/example.json prepared-roles
node --test scripts/specialists.test.mjs
```

To run a [chosen panel](../../review-lesson/references/tiers.md#the-tier-2-panel) instead of every role, name the roles and give the same list to both commands. The `quran` flag in the packet decides that one review, so leave it out of the list.

```sh
node scripts/specialists.mjs prepare packet.json prepared-roles --roles intuition,prerequisites,doubts,language,theory,rigor,research,assessment
node scripts/specialists.mjs reconcile packet.json private-ledger.json --roles intuition,prerequisites,doubts,language,theory,rigor,research,assessment
```

The `node --test` line needs a checkout of the repository. The release zips leave the tests out.

Each task file contains role, taskHash, system and user. The digest binds the role instructions and frozen packet. Send only one system and user pair per fresh isolated context. A task file or simulated reply is never evidence of an actual session. If only one message is available, delimit the role brief from untrusted data. Withhold the private key, ledger, other assignments and prior results.

The host maintains a private JSON ledger with exactly these fields.

| Record | Fields |
| --- | --- |
| Root | runId, authorSessionId, usedSessionIds, records |
| Each host receipt in records | runId, role, taskHash, sessionId, fresh, isolated, report |
| Specialist report | id, revision, role, taskHash, anchor, finding, evidence, repair, retest, references, verdict |
| Each item in references | url, locator, claim, openedOn |

Use opaque host-generated IDs without spaces. List every excluded session in usedSessionIds, including earlier revisions, drafting contributors, other readers and verifiers. Check fresh and isolated against real host metadata. Both must be boolean true. A missing, failed or unconfirmed session has no valid receipt. Reserve a runId per round. Never take session identity from model prose.

Each report quotes a short exact anchor from text, figure, routes or a probe. Provide nonempty findings, observed evidence, repair and a changed retest. Use verdict CLEAR, REVISE or PENDING. Web reviewers record the exact public locator, claim and date opened for each source. Source-dependent CLEAR requires a source. Quranic review needs separate links for the passage and commentary. Non-research reviewers use an empty references array and cite packet evidence or reproducible work. A verifier must inspect sources, relevance, dates and evidence.

```sh
node scripts/specialists.mjs reconcile packet.json private-ledger.json
```

Exit code 1 means invalid input or receipt. Code 2 means a pending check or mandatory repair. REVIEW_PENDING lists missing or uncertain work. REVISE takes precedence while preserving pending checks. Code 0 and VERIFY_RECORDS mean that the supplied records are structurally consistent and ready for provenance and subject verification. The result also gives `roles` and `scope`, which is `full` or `selected`. Never report a `selected` result as the full panel. These statuses confer no certification. Detecting replay of unchanged records requires the host's history. Never publish private ledgers.

## Optional host callbacks

```js
import { prepare, reconcile, runWithHost } from './scripts/specialists.mjs'
const jobs = prepare(packet)
const result = await runWithHost(packet, host, {
  wave: 2,
  signal: AbortSignal.timeout(300000)
})
```

Supply authorSessionId and usedSessionIds as above. Set wave to available concurrency. The timeout illustrates one scheduling choice. Use real host deadlines and honor the AbortSignal. Callbacks receive a context with runId and signal. They must return exact plain records parsed from one bound response. The host owns cleanup on rejection or failed reservation.

| Callback | Contract |
| --- | --- |
| preflight(packet, context) | Check the packet, authorized cutoff, attached render, privacy and unseen probes. Return {runId, safeToShare, unseen} with both booleans true only after checking. |
| openSession(role, context) | Reserve a fresh isolated session. context.tools is none or public-research. Restrict public lookup to permitted generic searches. No peer or shared-file access. Return {sessionId, isolated, fresh}. |
| runSpecialist(job, context) | Deliver one job to the reserved context.sessionId. Bind an actual response to {runId, sessionId, report}. The reviewer cannot supply the host receipt. |
| closeSession(sessionId, context) | Release only the host's own reservation. Retain IDs in private history even for incomplete work. |

The adapter reserves each wave before releasing material. A failed wave can leave partial work. Capture any exception as unresolved and preserve successful host receipts for inspection. Never change an earlier report's digest to fit a new packet.

Confirm provenance and inspect the evidence. Independently verify answers. Attach the repair, a new test and each parent's retry. Reopen affected branches after any material change. Keep new authors out of the fresh reviewer pool. Retest the edited material, parent uses and all three reader levels. When isolation is unavailable, give clearly labelled local feedback and retain pending assignments.
