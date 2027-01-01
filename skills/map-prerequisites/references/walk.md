# Follow a prerequisite all the way back

A reader stalls on the exponent in a logarithm. The powers lesson assumes the reader can double a pile. Teach copying one card at a time, return to the exact exponent question, then finish the logarithm. When reversing a doubling later needs the same copying skill, reuse that lesson and ask the second return question. Keep the answers to both questions separate.

The [example](walk-example.json) demonstrates this path. It is a navigation exercise. A complete book must also meet the subject, source, exercise and review requirements for every concept.

## With or without tools

1. Mark the exact unfinished step. Write the question to retry and why a smaller action is necessary. Repeat for that smaller action until a concrete demonstration is possible. Put each interruption on a stack. Distinguish required actions from optional context.
2. Teach one action, show why it works, then change the example. For a manuscript locate both worked cases. For a learner record only observed attempts. Keep skips visible.
3. Return to the most recent interruption. Ask the exact question and apply the result there, then change one condition. On a miss record the obstacle. Reopen the supporting lesson, change the representation, demonstrate it again and return to the same question. For a deeper gap, park the outstanding retry and reopen the earlier action first.
4. Give every required parent its own step, question, reason and retry. Audit the entire supplied route. A repeated active question indicates a cycle. Replace circular support with a concrete demonstration, or split introductory and formal meanings, then rebuild. Keep uncovered work open.

## Local helper

[walk.mjs](walk.mjs) uses Node 20 or newer, the adjacent [route renderer](routes.mjs) and the [shared rules](../../teach-topic/scripts/shared.mjs), so keep the skill folders together. No installation or network is needed. Use the [existing JSON format](routes.md) with a numbered step on every required edge. The optional top-level aliases object maps each synonym ID to a canonical ID or another declared synonym. One required use per child per lesson is supported. Split multiple separate interruptions in a single lesson into named sublessons. Use distinct IDs for distinct meanings.

From this directory run the following in an empty working area for outputs. Use fresh filenames for each checkpoint.

```sh
node walk.mjs walk-example.json --guide > linked.md
node walk.mjs walk-example.json --lane book --limit 2 > start.json
node --test walk.test.mjs routes.test.mjs
```

The `node --test` line needs a checkout of the repository. The release zips leave the tests out.

The complete guide keeps optional reading and returns. The action list visits required lessons only. To follow an optional branch, choose that concept as the root of a separate guide. The original short renderer still honours its display limits. Here the limit controls how many upcoming actions appear, eight by default. Traversal uses an iterative stack. The guide, dependency index and checkpoint must fit local memory. Split a very large course into connected volumes and retain each outside prerequisite and its outstanding return until checked.

The result is a coordinator record. Show the relevant teaching and question to the learner in their chosen language. Keep answers, evidence records and upcoming checks private. Read `next`, the exact `anchor` in the full guide and `paused`, the outstanding return path in nearest-first order. A retry also gives the interrupted sentence, child destination and reason for the excursion. `window` previews subsequent actions. Reading a window does not advance the route.

## Record a step

Copy the exact `key` and `ticket` from the next task into one JSON array called `events.json`. The example below illustrates a book editor's record after inspecting both cases. Replace the ticket with the current one. Never use manuscript records as learner attempts.

```json
[
  {
    "key": "study:double",
    "ticket": "copy the next ticket here",
    "action": "worked",
    "evidence": "Copy each card once, step 2 and its answer about one card",
    "changed": "Copy each card once, spoon example and the mismatch between six and eight"
  }
]
```

```sh
node walk.mjs walk-example.json --state start.json --events events.json --limit 1 > after.json
node walk.mjs walk-example.json --state after.json --lane learner --limit 1
node walk.mjs walk-example.json --state after.json --reopen study:double --reason-file reason.txt
```

The next book action after the example is the return to step 2 in the powers lesson. The learner lane still begins with copying. The third command shows how to revisit the recorded book action. Save its output separately if you intend to continue from that state.

| Action | What to record |
|---|---|
| worked | Book only. Give precise locators for the original and changed case in `evidence` and `changed`. A study task also needs both answer keys in the source lesson. |
| observed | Learner only. After a tutor checks the two attempts, record separate non-identifying evidence locators in the same fields. Use a new problem if a solution was seen. |
| skip | Learner only. Enter the reason in `evidence`. It stays in `skipped`. Reopen by key later. |
| miss | Either lane. Describe the exact problem in `evidence`. The next action points to its source, keeping the original retry open. |
| retaught | Repair only. Supply a different `method` and an example in `evidence`. The missed task returns. Another miss needs another change. If an earlier prerequisite is missing, add it to the guide or reopen it. |
| reopen | Use the command above for any recorded key. Dependent work in this lane also reopens. A pending repair is parked until its turn returns. |

A batch can follow the exact window order. Stop and refresh after a miss, reopening or edit. After a revision, pass the old checkpoint with the revised guide and no events first. Inspect `invalidated` in both lanes. Changing a question, source record, link or version changes the affected fingerprints and reopens upstream work. Bump the version when a linked source or external illustration changes without a JSON edit. Keep the old checkpoint when changing roots or courses.

The API exports `walk(guide, { state, lane, limit, events })`, `fullGuide(guide)` and `reopenEvent(guide, state, lane, key, evidence)`. Supply a prior result's `state` to the API. The CLI accepts the entire prior result or just its state. A single input may use a dash for standard input. Invalid input gives exit 1. Exit 0 means the command ran. Check remaining actions, repairs and skips independently. A recorded result is a caller assertion. Tickets detect stale routing and do not authenticate participants. No helper grades understanding, verifies sources, discovers every prerequisite or certifies mastery.
