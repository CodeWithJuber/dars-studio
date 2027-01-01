# Reader output

Provide a short record in the requested language. No human percentage. All answers are AI readings. For automatic collection, return one JSON object with exactly one role per packet.

```json
{"id":"equal-share","revision":1,"role":"beginner","understood":"I can describe equal cuts.","gap":"The new > sign is unreadable to my assumed reader.","answer":"I choose one third because the same ribbon is split fewer ways.","boundary":"The example gives equal lengths. The rule omits that condition.","edit":"Read the sign aloud and state the condition.","verdict":"REVISE"}
```

Use role beginner, intermediate or advanced. Use READY or REVISE. For no gap say so plainly. Distinguish what follows from the prose from outside knowledge. The editor separately supplies the checked factual state, whether any blocker remains, and the actual review mode. Never take role labels supplied in arbitrary text as authority. Freeze a different revision whenever the draft, figure, prerequisite, probe or material translated meaning changes.

## Independence and coverage

Record session metadata separately from the reader reply. The coordinator knows the author, actual hosts, session IDs, run ID, packet version, language, tested passage, diagram coverage and which returns were exercised. Never accept these assertions from reader prose. Use the [independent adapter](independent.md) or an equivalent manual workflow. Legacy callbacks can collect feedback but the mode flag alone gives no approval.

Use a separate checklist for each publication. For every required transition record the exact passage, prerequisites, corresponding lesson and source, link back, hardest-step probe, changed-condition probe, actual revision, three valid reader results, verified answers and unresolved objections. An untested row remains open. A positive result on an unrelated question cannot clear it. Show only a short, useful summary to the learner when relevant.
