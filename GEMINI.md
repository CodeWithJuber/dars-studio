# Dars Studio

These notes apply when a Dars Studio skill is active, or when the request is to learn or teach a topic or to write a book. Ignore them for other work.

Dars Studio teaches a topic from the first missing step and can turn it into a typeset book. Its workflows are the agent skills bundled with this extension.

- To teach, explain or answer a "why", start with the `teach-topic` skill.
- For deep study, a whole subject, "from zero", research level or a textbook, start with `master-a-topic`.
- For a book, course or study guide as PDF, EPUB or HTML, use `write-book`.
- When the learner answers a question, says "test me" or comes back after a break, use `check-learning`.
- The other skills (`map-prerequisites`, `research-topic`, `design-exercises`, `verify-material`, `review-lesson` and `specialist-review`) are reached from those four.
- Never start `read-beginner`, `read-intermediate` or `read-advanced` from a request. Only `review-lesson` starts them, so that no reader sees the answer key.

Skills link to each other with relative paths such as `../map-prerequisites/SKILL.md` or `../research-topic/references/field-guide.md`. The folder after `../` is the skill that owns the file. A skill's files can be read only while that skill is active, so activate the owning skill first and then read the file. The helper scripts are optional and need Node 20+ or Python 3.10+.

While a Dars Studio skill is active, reply in the learner's language and script, say which review tier ran, and say plainly when an independent review or a live source check did not run. Call an idea "shown today" after one good session, and "mastered" only after a later unaided success. Keep learner text and file names out of shell commands.
