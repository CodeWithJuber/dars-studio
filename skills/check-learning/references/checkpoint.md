# Keep what was learned

A checkpoint is one small JSON file that remembers which ideas are due for a recheck. Make one only when the learner wants it. They hold the file, and deleting it deletes the record. Nothing is stored anywhere else and no reminder is set.

## What it holds

| Field | Meaning |
|---|---|
| `idea`, `id`, `group` | The idea in one line, a short name for it, and the kind of method it uses. Never a person, a score or an answer |
| `state` | practice, helped, demonstrated or retained |
| `lastShown`, `nextDue`, `interval` | When it was last shown, when to check again, and the gap in days |
| `seed` | A number that rises with every attempt. Use it to change the next question, so the learner never repeats the one just seen |

The gaps start at 1, 3, 7, 21 and 60 days. They are a product choice, not a proven best schedule. Shorten them before an exam.

## In a session

1. **Ask for the file at the start.** Without one, start fresh. Never rebuild progress from memory.
2. **Run `due`** and test those ideas before teaching anything new. Write a fresh question for each, and do not show the earlier lesson first. The list mixes groups where it can, so the learner must choose the method.
3. **Record each attempt** as `unaided`, `helped` or `missed`, by the rules in [check-learning](../SKILL.md).
4. **Hand back the new file** and say in one line what is due next and when.

`demonstrated` becomes `retained` only after an unaided success on or after the due date. A second success on the same day changes nothing. A miss sends the idea back to practice with the shortest gap.

## Commands

Run from the check-learning directory with Node 20 or later, under the [safe command rule](../../teach-topic/references/running-helpers.md). Write each result to a new file name. Redirecting onto the input empties it before it is read.

```sh
node scripts/checkpoint.mjs new > review-1.json
node scripts/checkpoint.mjs add review-1.json --id equal-groups --idea-file idea.txt --group ratios > review-2.json
node scripts/checkpoint.mjs due review-2.json
node scripts/checkpoint.mjs record review-2.json --id equal-groups --outcome unaided > review-3.json
```

`-` reads the file from standard input. `--date YYYY-MM-DD` sets the day and `--intervals 1,3,7,21,60` sets the gaps for `record`.

## Without file tools

Give the learner a table to keep and paste back next time. Apply the same rules by hand.

| Idea | State | Last shown | Next due | Gap | Seed |
|---|---|---|---|---|---|
| Equal groups | demonstrated | 2027-01-01 | 2027-01-02 | 1 | 1 |

Treat a pasted file or table as the learner's claim about the past. The recheck decides what they can do today.
