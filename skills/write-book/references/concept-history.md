# From a historical need to a checkable argument

Start with the actual previous edition. List the sections, their learning goals and what students must already know. Reuse verified explanations and correct broken ones. Give every important concept a motivating problem and the documented context in which a relevant method was used or developed. Group closely related ideas when they share a history. Name later connections as modern interpretations. Do not invent priority, a first inventor or a quotation. Where historical evidence is inconclusive, describe the gap or give an attested application.

Use sources with a stable title and location, preferably original documents or scholarly histories. Check the exact historical assertion and date. Separate the historical example from the present derivation. A later textbook can establish a modern calculation without establishing a first discovery.

Before a proof, fix notation and units, list the conditions for that result and identify the earlier results being used. Ask why the conclusion should be true. Develop a precise diagram, label the axes, mark the scale and explain the intended inference in words. Prove the steps and give a boundary case. Distinguish definitions, experimental inputs, axioms, modelling choices and proved conclusions. Explain negative results and where an extension would require new evidence.

For a proof sequence, use proof_check.audit. For the additional coverage check use audit_topics in concept_check.py. Pass a distinct named thread for each main concept with a history source, context, intuition, prerequisites, diagram description, argument and problem ID. Supply the printed numbers for the history, explanation, diagram, proof, prompt and solution. Derive them from the exported book. Verify the PDF text and the destinations separately.

## Independent reading

After drafting, freeze student text and visual descriptions. Assign separate beginner, intermediate and advanced readers in clean contexts when available. Give all three the same text and problems. Assign the first reader to decode terms and make a first attempt, the second to adapt the method and test units, the third to check proof hypotheses and try to construct a counterexample. Each must explain an actual step, answer a specific problem and examine a boundary. Do not supply the key or ask one reader to compile the other reports.

Use the existing report fields and keep the reader identity separate. Compare every attempt to an independently checked answer. Review unresolved disagreements before releasing. Changes to the mathematics require new student packets and follow-up checks. Use audit_readers on chapter records with distinct reader contexts and revision numbers. Distinguish rechecks from initial reviews, sampled images from full text and AI feedback from human review. Never infer comprehension rates from model responses. These checks are structural. They cannot establish source authenticity, proof validity or genuine agent isolation on their own.

## Concept omissions in long works

Use [the inventory and demonstration checks](../../master-a-topic/references/depth.md) before relying on page coverage. Run audit_topics with the independently prepared expected_ids as a fourth argument and expected_chapters by ID as the fifth. Compare missing IDs with the actual book, figures, keys and alternate terms. A scan or ID match alone never certifies instructional sufficiency.
