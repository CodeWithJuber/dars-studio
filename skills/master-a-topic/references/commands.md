# Run a scoped lesson

A host can apply these procedures by reading the records. The optional helpers use Node 20+ and Python 3.10+. Start in the plugin root and use a separate working directory for private outputs. Do not send source records or learner work to public services. A clock may differ from the learner's date. Use the actual date from the conversation for live checks.

The quoted topics below are fixed examples. Put a learner's own topic in a file and pass `--topic-file`, by the [safe command rule](../../teach-topic/references/running-helpers.md).

## 1. Search and locate the first use

```sh
node skills/research-topic/scripts/plan.mjs "Why do logarithms count doublings?"
node skills/research-topic/scripts/plan.mjs "How should a historian caption a photograph?"
```

Run the assignments using the host's permitted sources. Log opened material using [the research record](../../research-topic/references/field-guide.md). Update the list when an explanation depends on a new idea. For a supplied edition create a watch list by copying the structure of [the math example](math-watch.json) and changing all IDs and aliases for the actual subject. Terms are literal, case folded and Unicode normalized. Use substring true for languages without word separators if needed. Named mathematical symbols are examples only.

```sh
python3 skills/master-a-topic/scripts/scan.py terms.json edition.pdf --hits first-uses.jsonl
```

PDF text extraction needs PyMuPDF. A UTF-8 text file with form feeds between pages or a JSONL file with a text property per page works with Python alone. Use --offset for a later volume. The scan reports the first matching context per term per page. A million short records can be read sequentially. The alias list, current page and summary must fit memory. Never interpret a text hit as a lesson or a miss as proof of absence. Manually inspect diagrams, mathematical glyphs, images, implicit operations and false positives. A restricted source stays in the authorized workspace.

## 2. Build and check the topic

The [logarithm case](course.json) and [photo case](photograph.json) are compact format examples, not finished courses. Their dates are frozen for repeatable tests. Rebuild content and dates for a live project. Update language, captions and labels. Each file carries a root, an independent inventory and an array of lessons. Use one root per connected learning objective. For every child supply a lesson and an inventory row. For large projects use the [course index procedure](depth.md) across volumes.

- Give each inventory item a distinct id, a specific need, a firstUse locator and an origin. Freeze the inventory before composition. Reconcile new items in both lists.
- Match the lesson keys in the example. Provide an act a learner can already perform or a demonstrated foundation when there is no child. Keep actual historical evidence separate from the reconstruction. historySource is a one-based source index. Use mode proof, demonstration, evidence or interpretation as applicable. Place an intervention before the likely mistake. Include a visual construction, its text equivalent and a result obtainable from it.
- Each reasoning move has a why. Each needs entry gives the child ID, its reason, the exact resume question, the one-based reasoning step at which to apply the result, and a changed application. To interrupt earlier, add before with the name of an earlier field such as scene, misconception, intervention or visual. The returned result is still applied at the named reasoning step. Split multiple interruptions for one child within a lesson into distinct parent sublessons. Human editors verify the actual first use.
- Attach research records as an optional research object keyed by lesson ID. Each record's units must include that ID. Missing or incomplete records remain pending. Never change a date to clear a stale check. The two probes are held out of the readable guide. Use unique fresh probes for real assessments. A private, separately solved key stays with the verifier.
- Keep each string on one logical line. The helper checks presence, certain repeats, routes and consistent IDs. It cannot assess the quality of prose, find every missing dependency, or confirm that a rehearsal was actually done.

```sh
D=skills/master-a-topic
node "$D/scripts/course.mjs" check "$D/references/course.json" - 2026-12-29
node "$D/scripts/course.mjs" read "$D/references/course.json" - 2026-12-29
node "$D/scripts/course.mjs" guide "$D/references/course.json" - 2026-12-29 > route.json
node skills/map-prerequisites/references/walk.mjs route.json --lane book --limit 2
node "$D/scripts/course.mjs" jobs "$D/references/course.json" log-count 2026-12-29 > assignments.json
node "$D/scripts/course.mjs" jobs "$D/references/photograph.json" caption 2026-12-29 > photo-jobs.json
```

The last argument in these examples is a replay clock, never a default cutoff. Omit it to use the host's calendar date. The read command provides navigable Markdown with delayed keys. Use it to inspect the teaching route before typesetting the manuscript. The guide command emits JSON including keys for the coordinator. Follow [the window and retry guide](../../map-prerequisites/references/walk.md) to continue using the last state. An exit code of zero only means the draft compiled.

## 3. Dispatch and reconcile

Use the prepared output privately. Send each job's own system and user strings to a separate, fresh, approved context. Never send the jobs bundle. Validate every input string for clues, private information and source permissions first. Deliver the accessible rendered visual separately when a picture is required. The specialistPacket can be saved as the source packet for [reconciliation](../../specialist-review/references/dispatch.md). The three readers use [their separate workflow](../../review-lesson/references/independent.md). Keep reviewer-generated results and verified host records. The observed panel and the planned panel can differ.

For changes to an example, source, prompt, child or figure, update affected revisions and repeat the affected tests with new probes. After successful checks, run the final [book release procedure](../../write-book/references/release-pass.md) on the exported file. A changed filename or copied report cannot carry a verification result into a new revision.
