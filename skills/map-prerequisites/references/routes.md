# A linked study guide in one Markdown file

For a deep lesson follow [walk and resume](walk.md). This older limited preview is for inspecting the map only. A new call to the preview alone does not advance a paused question.

Start with the learner’s question. For each step that may stall, write the precise question to resume, explain why the smaller idea helps, and give that idea its own short lesson. A learner can follow a link down several levels and use **Resume** to come back one question at a time. For a shared lesson, choose the question you left.

The optional [local helper](routes.mjs) takes UTF-8 JSON and writes Markdown. Use Node.js 18 or newer. It needs no packages, account or network. From this directory, run the following commands with a local input file.

```sh
node routes.mjs --plan guide.json
node routes.mjs guide.json > guide.md
node --test routes.test.mjs
```

The `node --test` line needs a checkout of the repository. The release zips leave the tests out.

Use a new output path. Shell redirection can truncate a file before validation runs. A single `-` reads standard input. An ES module can import `planGuide(data)`, `renderGuide(data)` and `defaultLabels`. The first two return a plan object and a Markdown string respectively. Invalid input throws.

Open the result in a Markdown reader that keeps HTML anchors and same-document links. Try the longest route and each shared return in the intended viewer. If it strips anchors, use titles and the printed return questions. In conversation, keep the same questions on a return stack. No script is necessary.

## Input

Use a single line of plain text for each string. Preserve the learner’s language and script. The renderer escapes supplied markup. Unknown fields, blank strings and unsupported values fail validation.

| Field | Content |
|---|---|
| `root`, `concepts` | Goal ID and a nonempty array of lessons. |
| `limits` | Optional object. `depth` defaults to 6 edges and may be zero. `nodes` defaults to 24 lessons and includes the goal. Both are integers. |
| `labels` | Optional object for translated headings and navigation. Missing keys use English. |
| `id`, `title`, `question` | Unique lowercase ID beginning with a letter, a clear title and an observable task. Use ASCII letters, digits and single internal hyphens for IDs. |
| `version` | Optional positive integer, default 1. Use a single meaning and version per ID. Revisit dependent tasks after a change. |
| `steps`, `example` | At least two strings describing actions and reasons, then a worked example with intermediate results. |
| `check`, `transfer` | A short attempt and a distinct task in a new context. Optional `answer` and `transferAnswer` go in a key at the end. |
| `sources` | At least one object with `title`, `locator` and `type`. Give a page, section, timestamp or specific derivation, and say what kind of evidence it is. A source may include an absolute HTTPS `url` without credentials. |
| `links` | An array, empty at a leaf. Each entry has a target ID `to`, a `kind`, a reason `why` and a verbatim `resume` question. Optional `step` places the question immediately before that step, counting from 1. Otherwise it appears before the walkthrough. Use each target once per parent. |

Use `required` for a skill essential to the selected method. The other kinds are `useful`, `alternative` and `enrichment`. If a learner selects an alternative, revise the required links to match that method before regenerating the guide. A required link inside an optional branch applies locally to that question.

Translate any of these keys in `labels`. Keep the distinction between an incomplete route and an unassessed learner.

- Navigation uses `goal`, `route`, `optional`, `required`, `useful`, `alternative`, `enrichment`, `resume` and `why`.
- Lessons use `version`, `unassessed`, `question`, `step`, `example`, `check`, `transfer`, `sources` and `answers`.
- Limits use `incomplete`, `nextWindow`, `depth` and `nodes`.

## Small example

Save this example as `guide.json`. The arithmetic is shown in the guide itself. Each source entry identifies where to inspect the reasoning. For factual claims, supply the actual checked references.

```json
{
  "root": "packs",
  "concepts": [
    {
      "id": "packs",
      "title": "Snacks for a walk",
      "question": "How many dates are in three packs of four?",
      "steps": [
        "Mark three boxes, one per pack. Put four dots in each box.",
        "Read the boxes from left to right. Add four each time to get 4, 8, then 12 dates."
      ],
      "example": "For two packs of five, count 5 in the first and another 5 in the second. That gives 5 + 5 = 10 dates.",
      "check": "How many dates are in four packs of two?",
      "transfer": "A shelf has three rows of five books. How many books are there?",
      "answer": "Count 2, 4, 6, 8 dates.",
      "transferAnswer": "Add one row at a time to get 5, 10, 15 books.",
      "sources": [{"title": "Three boxes of dots", "locator": "Snacks for a walk, steps 1–2", "type": "Counting demonstration"}],
      "links": [{"to": "count-on", "kind": "required", "step": 2, "why": "Each pack adds four to the running total.", "resume": "Eight dates are counted. What total comes after the last four?"}]
    },
    {
      "id": "count-on",
      "title": "Counting on",
      "question": "If you have eight and add four, which number do you reach?",
      "steps": [
        "Keep eight as the starting value. Raise one finger for each new item.",
        "Say 9, 10, 11, 12 as you raise four fingers. The last number counts all the items."
      ],
      "example": "Start at 5. Two new items take you to 6 and then 7. So 5 + 2 = 7.",
      "check": "Start at 6 and count on three. Where do you finish?",
      "transfer": "You are on step 7 of a stairway. Which step do two more steps reach?",
      "answer": "7, 8, 9. Finish at 9.",
      "transferAnswer": "Step 8, then step 9.",
      "sources": [{"title": "Four fingers", "locator": "Counting on, step 2", "type": "Counting demonstration"}],
      "links": []
    }
  ]
}
```

## What the plan guarantees

- Exit 1 means invalid input. Missing targets, even optional ones, and required cycles anywhere in the supplied graph fail before output. A cycle report lists the loop. Separate the introductory idea from the advanced one or teach the mutually dependent actions together, then validate again. Optional cross-links can form loops.
- Exit 2 means the required route exceeded the window. The guide shows the interruption, target ID and limit. `requiredMapped` is false and `order` is empty. Keep the parent guide open, use the blocked target as a new root for a smaller guide, then return to the recorded question. A larger window is also possible.
- Exit 0 means all required lessons fit. `order` lists prerequisites before parents, once per ID. `included` lists the goal first for browsing. `optional` lists only the extra lessons shown. Unrelated lessons stay outside the guide. Optional omissions can appear in `frontier` without blocking the goal.
- The planner validates the full input iteratively. Limits bound the reading window. A shared required lesson uses its longest required distance from the goal, so a short route cannot conceal an overlong one. The planner reserves space for required lessons before adding optional material. Each omitted link from a displayed lesson has a `frontier` record with `from`, `to`, `kind`, `resume`, `reason` and `blocksRoot`. No link points to an absent section.
- The plan always records `assessment` as `unassessed`. A link, example, answer key or complete map provides no evidence of a learner’s performance. Check results separately with the learner. The tool checks structure only. A human or tutor still checks source support, the worked steps, the need for each prerequisite and the novelty of each task.
