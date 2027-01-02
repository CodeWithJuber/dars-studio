# Changelog

The newest version is first. The number matches `version` in `plugin.json`.

## 0.13.0

**Behaviour to know about**

- Dars Studio is now under the [MIT licence](LICENSE). The bundled fonts keep their own licence and the sample pictures are listed separately in [SOURCES.md](skills/write-book/assets/SOURCES.md).
- The Quran-informed review of the teaching design was already on by default for deep work, but the README did not say so. It is now stated in the README, announced before it first runs, and turned off by asking.
- Reviews have [three tiers](skills/review-lesson/references/tiers.md). Ordinary teaching gets a self-check, a lesson for others gets three readers, and a book or deep course adds specialists. The tier that ran is always named.
- "Mastered" now needs a later success without help. One good session is "shown today".
- The book builders reject unknown or mistyped fields and name them. A manuscript with extra fields that used to be ignored must drop them.

**Added**

- A [portable checkpoint](skills/check-learning/references/checkpoint.md) for spaced review, and a rule for mixing earlier ideas into practice.
- "Use when" and "do not use when" in every skill description, an order of precedence, a limit on how deep to go, and short rules for exams, graded work and children.
- A [safe command rule](skills/teach-topic/references/running-helpers.md) that keeps learner text out of shell commands.
- Tests for the whole book builder, including a real browser check of the HTML reader.
- Package checks for secrets, symbolic links, skill lists and display names. Releases carry checksums and a build attestation.
- This changelog, a contributing guide, issue forms and a sample book.

**Changed**

- The Node helpers share one set of input rules: one error format, https links only, `-` for standard input, a size limit, and a time limit on reader, verifier and reviser callbacks. They need Node 20 or later. `core.mjs`, `course.mjs` and `plan.mjs` exit 2 on bad input, the others keep their documented codes.
- The specialist helper can run a chosen set of roles, and its result says that it was a selection.
- The same source gives the same EPUB bytes. The HTML reader carries a Content-Security-Policy.
- Print PDFs now show the hints that they used to drop.
- The zips no longer contain tests, and the Gemini app and chat packs no longer contain dead links.
- CI runs on Linux, macOS and Windows, finds tests by itself, and installs the built zip with six vendor CLIs before a release.
- A release can be started from the Actions page as well as by pushing a tag.

## 0.12.0

One plugin for Claude, ChatGPT and Codex, Gemini, Kimi, Cursor, Copilot, Qwen and others, built from one manifest.

Use [whole-manuscript verification](skills/verify-material/references/integrity.md) for item-level review, notation checks, review invalidation and independent retests. The new Python tools run offline. All teaching materials, evidence and model dispatch remain with the host.

Begin with the actual question or object. Each essential detour has its own lesson and evidence and returns to the exact parent step. If the learner says the explanation failed, change the demonstration and reopen that dependency. Keep the person's actual progress separate from the quality of the draft.

- [Input and source choices](skills/teach-topic/references/inputs.md) and [how to repair an explanation](skills/teach-topic/references/repair.md)
- [Teaching evidence](skills/teach-topic/references/learning-evidence.md) and [ethical design choices](skills/teach-topic/references/principles.md)
- [Build a linked route](skills/map-prerequisites/references/routes.md) with [worked examples](skills/map-prerequisites/references/examples.md)
- [Independent reader handoff](skills/review-lesson/references/independent.md) for hosts providing isolated reviewers and a separate verification step

The legacy gate and callbacks still accept feedback. A plain mode or isolation flag no longer produces editorial approval. Use reviewIndependent with host receipts for a verified automated round. For a host with only one context, continue teaching and mark separate review pending.

Three dedicated reader roles check a learner-facing draft. The [portable bridge](skills/review-lesson/references/bridge.mjs) takes host-provided callbacks. Give each reader a fresh context without the key. When the host only offers a single model context, identify that limitation. AI feedback alone cannot establish human learning.

The sample story illustrations belong to the example. The geometry is computed from data. Lora and DM Sans include their OFL notices in the book assets. Use your own byline and licensed art when publishing a new book. The regular PDF uses compact scrolling pages. The `--print` option retains fixed-size pages.

## 0.11

Deep study.

- Start with [master a topic](skills/master-a-topic/SKILL.md). Reconcile learner goals, an independent field inventory and actual first uses. Each lesson covers need, history, earlier alternatives, intuitive reconstruction, visual reasoning, failure conditions, worked decisions and transfer. See [five repair examples](skills/master-a-topic/references/repairs.md).
- Use [the researcher](skills/research-topic/SKILL.md) to check historical context, current primary work, expert objections and teaching resources. Resolve today's date for every live course.
- Run [the resumable route](skills/map-prerequisites/references/walk.md) for a deep detour. The simple planner now walks the whole supplied map by default. Explicit small windows remain previews.
- Use the [specialist coordinator](skills/specialist-review/SKILL.md). It has 15 teaching briefs including a Quran-informed design review, 14 when that one is turned off. The three independent readers and verifier remain separate. A job request does not prove the host ran it.
- Try the [working commands](skills/master-a-topic/references/commands.md) for a Roman Hinglish mathematics example, an English historical interpretation and an edition scan. The two draft examples deliberately make no claim of completed research or learner mastery. The dated tiling research record illustrates partial source coverage.

## 0.9

Added [concept histories and independent review](skills/write-book/references/concept-history.md). It joins sources, conditions, visual explanations, proof routes and checked answers to the pages students actually receive. A separate check tracks three blind reader roles and their revisions.

## 0.8

Added [proof-based books](skills/write-book/references/proofs.md). It tracks dependencies and hard problems, checks printed routes and distinguishes a mathematical proof from a model assumption or a numerical check.

## 0.7

Added [series editing](skills/write-book/references/series.md) and checks for progression, practice, definitions, diagrams and edition claims.

## 0.6

Added [a final publication pass](skills/write-book/references/release-pass.md) with print and digital checks, arithmetic practice generators and verified course labels.

## 0.5

Added [course checks](skills/write-book/references/course-pass.md), delayed practice, two-step support, measured reading routes and nested PDF table and list tags. Import check_course and Structure from edition.py when composing a full course.

## 0.4

Added a [whole-book editorial pass](skills/write-book/references/volume.md), practice and routing checks, plus optional tagged PDF support for custom ReportLab compositions using pypdf 6. The standalone examples retain their original formats.
