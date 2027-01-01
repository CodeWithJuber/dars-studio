# Five repairs to rehearse before teaching

These are joining steps and test cases for authors. Expand the actual prerequisites for the learner. They are not five finished chapters. Change the object, counterexample, history and application when changing subject.

## 1. Why is the extra amount above two possible?

Separate a rate from a multiplier. Build a thought experiment with a substance that produces more of itself at one litre per hour for each litre present. Start with one litre. In one vessel only the original litre produces. In the other, each newly made part starts producing immediately at the same rate per litre. Pause before adding any formula.

The original produces one litre spread evenly throughout the hour in both vessels. In the second vessel the first new portions have almost an hour left, the last almost none. Pair portions born equally far from the midpoint. They have an hour of producing time together, so the average is half an hour. That explains the next half litre. The following generation is born more often late in the hour. Repeating the same half-hour average would now be wrong.

Draw a time strip from 0 to 1. At time t a fixed original contributes 1. Its output so far is t. The next output is the area below a line rising from 0 to t over width t, or t²/2. The following output sums those t²/2 contributions from the start to t, giving t³/6. Open a child lesson on accumulation and the power integral if this step is new. At one hour the successive amounts are 1, 1, 1/2, 1/6 and so on. A truncated list needs a tail argument before claiming an exact value.

A foundation route that avoids circularity starts from signed area under 1/u for u positive. Horizontal scaling by a cancels vertical scaling by 1/a, so areas for a product add. The area grows continuously. At 2 it lies strictly between 1/2 and 1, and at 4 it exceeds 1. Call the unique endpoint for area 1 e. For h positive, endpoint rectangles bound the area from 1 to 1+h by h/(1+h) and h. Substitute 1/n and multiply by n. The area for (1+1/n)ⁿ tends to 1, so the endpoint tends to e by strict increase and continuity. Derive the inverse slope and continuous equation in separate lessons. The multiplier e applies over one unit of accumulated relative rate. At a constant half per hour this takes two hours. A tank receiving a fixed litre each hour follows a different rule.

History lead. [MacTutor, The number e](https://mathshistory.st-andrews.ac.uk/HistTopics/e/) discusses Bernoulli's 1683 interest question and Euler's notation. The vessels are a teaching invention. Test transfer by changing the initial volume and then changing the rate.

## 2. Why does a wheel keep the same ratio?

Mark a wheel rim, roll it once without slipping, and measure the straight distance. Stretch a second drawing by the same factor in every direction. A bigger wheel travels farther. Predict which distance stays unchanged when stated in wheel diameters. Show the centre, diameter, point of contact, full revolution and unrolled length on the drawing.

For a flat Euclidean circle, every chord of a polygonal approximation scales by the same factor as the diameter. Its sum therefore scales by that factor. Taking the limiting length preserves this relation. Teach similarity, chord sums and curve length before using this as a formal proof. The invariant ratio is π. Measuring one wheel estimates the value but cannot prove invariance. Without the shared ratio, one could still roll each wheel individually to calibrate it.

A wheel 40 cm across travels 40π cm in one ideal turn. For ten turns this is 4π metres. A slipping wheel can turn ten times without travelling that far. [MacTutor, A history of Pi](https://mathshistory.st-andrews.ac.uk/HistTopics/Pi_through_the_ages/) describes Archimedes' bounds. Draw inner and outer polygons and distinguish an upper bound from an exact fraction.

## 3. Why does reversing a square need a chosen sign?

Build a square with 25 equal tiles. Count the five rows and five columns. Ask for an edge before showing √25. An edge length is nonnegative. In a signed number puzzle both 5 and −5 square to 25. The expression √25 picks 5, while solving x² = 25 asks for every solution. For real x the distance of x from zero gives √(x²) = |x|. Check x = −3 and x = 0.

For a 10 m² square floor, 3 m is too short and 4 m is too long. Square candidate lengths to narrow the interval. Since 3.16² = 9.9856 and 3.17² = 10.0489, a 3.16 m strip falls short. Trial and checking still work without a square-root key. Explain how narrowing intervals, existence and measurement tolerance differ.

[MacTutor, Babylonian Pythagoras](https://mathshistory.st-andrews.ac.uk/HistTopics/Babylonian_Pythagoras/) describes tablet YBC 7289 and an approximation to √2. The surviving digits alone do not specify the original computation method.

## 4. What exactly is a logarithm counting?

Use the [card demonstration](course.json). Count changes, not snapshots. Mark a gap only when the machine runs. A multiplication by two appears once in each gap. A changed start matters. Starting with three and ending at 24 means a factor of eight. Reverse by pairing, then reconstruct the product. Without logarithm notation one can count rounds directly.

For integer rounds first explain what fails at a target of six. Separate an exact integer answer, a threshold decision and a real-valued exponent. For the real extension, teach continuity and monotonicity of b raised to x for b positive and different from 1. Include b below 1. Base 1 cannot distinguish inputs because every output equals 1. [MacTutor, John Napier](https://mathshistory.st-andrews.ac.uk/Biographies/Napier/) covers the 1614 publication and differences from modern usage.

## 5. Can a photograph prove why a market is empty?

Use the [caption lesson](photograph.json). Two rival stories predict the same visible scene. Reveal the caption only after comparing both. The decisive step is identifying evidence that could distinguish the stories. Ask for one sentence suitable for publication and one check that would justify a stronger claim. Return to the original headline. Transfer to a recording in which a sound is absent. A calculation would not settle what somebody intended.

Each history link above is a starting source. Reopen the relevant section, record the claim and date, and use the [research procedure](../../research-topic/SKILL.md) for new work. Never infer an actual historical motive from a convenient teaching story.
