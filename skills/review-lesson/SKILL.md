---
name: review-lesson
description: "Test whether a finished lesson or chapter can be understood, using separate beginner, intermediate and advanced AI readers, then repair and retest. Use when someone asks to review a draft, and before a lesson is given to others. It picks the review tier. Do not use for fact checking (verify-material) or a learner's own answers (check-learning)."
---
# Test whether the teaching itself is enough

Pick a [review tier](references/tiers.md) first and report the one that ran. This skill is Tier 1. For books, full courses and doubts that survive a repair, Tier 2 adds the [specialist reviews](../specialist-review/SKILL.md) alongside this three-reader panel. Keep their tasks and receipts separate. The source investigator, teacher and author cannot certify a lesson they helped write. Check [coverage of individual concepts](../master-a-topic/references/depth.md) before and after revision.


Keep writing, independent reading and verification separate. The author writes. The coordinator freezes and distributes. Three distinct AI readers test. A verifier solves the problems and checks the underlying sources separately. The editor resolves disagreements and records outstanding issues. A writer or reader cannot count as their own independent verifier. If only one coordinator can check the key, identify the check as local and leave external verification unclaimed.

## Freeze the material

- Make a coverage list of the required steps, transitions between concepts, symbols, diagrams, worked reasoning and final task. Quote the actual sentence where each essential prerequisite is first used. Include the learner-visible child units and their individual return points. Check every mandatory path in both directions, including one intentional skip and re-entry. A sample cannot clear an entire chapter.
- For each teachable unit or compact set, prepare the [packet and reports](references/report.md). Include the original teaching language, minimal prior actions, exact student-facing text and accessible illustration. Two distinct unseen probes accompany each packet. The first forces reconstruction of the hardest transition. The second changes a condition or context so a memorized rule can fail. If neither probe tests a difficult line, add another packet. Never rely only on the opening example or easy exercises. For longer work pair independent tasks with each critical passage. Withhold grading keys, solutions to probes, writer's notes, personal history and other reports. Check that objectives, captions and options do not give the answer away. A solved teaching example remains visible.
- Solve and check an independent key before looking at reader work. For open tasks define acceptable alternatives and disqualifying errors using evidence. Check the examples, source claims and key with [verification](../verify-material/SKILL.md). Use [practice design](../design-exercises/SKILL.md) for learner practice. Keep editorial probes separate from practice and future learner assessments.

## Dispatch real independent readings

Whenever agent tools and host permissions allow, explicitly run three fresh, separately assigned contexts for every review round. Disable inherited context, shared memory, peer access and tools. Supply the same frozen learner packet to all three and only the assigned role instructions. For a host with context forks, select an empty fork. Keep the key outside all three. Do not create one shared group chat or ask the author for three voices. Run in parallel if possible. If the host cannot provide clean contexts, do a useful local critique, label it self-review and mark independent checks pending. Avoid false claims about isolation, human readers, different providers or real learning.

| Role | Exclusive responsibility beyond the two common probes |
|---|---|
| [Beginner](../read-beginner/SKILL.md) | Trace the first unjustified operation or word. Try the first action and point to the exact child and return question. |
| [Intermediate](../read-intermediate/SKILL.md) | Apply the idea on a changed surface, identify a tempting error, test the repair and the re-entry point. |
| [Advanced](../read-advanced/SKILL.md) | Attack the strongest inference, scope, diagram and source-to-claim fit with a counterexample. Identify anything needing independent verification. |

Record actual host run, session and revision bindings outside the packet. Compare only after collecting the entire round. Do not relay another reader’s hints or answers to the others. Treat a duplicate context, a copied report, missing reply, failed task, absent source check or stale packet as pending or needing repair. An AI reader who supplied missing knowledge from their own training has found a defect even if the answer is correct.

## Decide and repair

Compare both responses from every role with the independently checked key. Check the earliest gap, the hardest line and the exact return to the parent. Record concrete evidence and what remains untested. A material defect or REVISE report blocks approval. Resolve factual disagreement from sources or demonstration, never by vote. Missing reader coverage means pending. The learner's own confusion reopens a passage even after an editorial pass.

Repair the smallest failing passage or child, change the representation and reset affected parents. Increment revision for any change to content, language, diagram, prerequisite, criterion or probe. Freeze again, replace exposed probes and run all roles on the affected revision in fresh contexts. If only the same sessions are available, label a recheck and keep fresh review pending. After two repairs with unresolved issues, preserve useful work with a visible limitation for a subject editor. Never label a draft approved merely because the limit was reached. A successful assessment covers this precise packet only.

For an authorized Node host use [the independent coordinator](references/independent.md) with [independent.mjs](references/independent.mjs). Existing [job preparation](references/bridge.mjs) and [legacy callbacks](references/review.mjs) can prepare feedback. A caller’s isolation flag alone cannot establish independent review. Manual hosts should use the same assignment, evidence and revision criteria. Never invent a callback run.

Before approval apply the [whole-book checks](../write-book/references/volume.md). In addition to the three reader runs inspect assessment and routing, layout and access, and editorial consistency. Test a late chapter as carefully as the first. Track all supplied review findings to fixes or visible limitations.

For course revisions use [the exported edition checks](../write-book/references/course-pass.md). Test guided and skip routes, then reconcile old findings with page evidence.

For release reviews check [the final files](../write-book/references/release-pass.md). Include a cold start, a skip path, a printed recovery with no links and a boundary case. A request for a perfect score sets a goal. Report the tests actually passed and remaining limitations.

For series, include the second lesson, earlier prerequisites, a mixed question and a hard boundary in the [review](../write-book/references/series.md). Verify a reader can follow printed page numbers without active links.

For advanced books follow [the proof edition workflow](../write-book/references/proofs.md). Give all three roles the same frozen student material without answer keys. Test language and the first new inference, transfer to changed assumptions, and failure at a boundary. Trace real proof objections back to precise lines and use fresh sessions for the same three roles to check the revisions. Separate coverage of the manuscript from the smaller set of independent exercise attempts.

For a multi-volume revision with independent readers, follow [the review protocol](../write-book/references/concept-history.md). Exclude solutions, hints, previous reports, personal data and author notes from the student packet. Give each reader its own context and role. Use [the record checks](../write-book/scripts/concept_check.py) for every chapter. Save the tested text, coverage and follow-up scope separately. A record can confirm that work was logged. Inspect the mathematics yourself.

## Extended manuscript checks

Declare whether the assignment concerns readers, mathematical correctness or both. On full reviews compare actual item IDs against the frozen inventory. Ask for specific calculations or objections and open all changed parents again. Follow [the item review protocol](../verify-material/references/integrity.md).
