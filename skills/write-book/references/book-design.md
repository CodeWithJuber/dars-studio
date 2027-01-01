# Decisions for an actual book

## Start with the reading experience

The book needs a reason to turn a page. Describe the idea the reader should carry across a page turn before prescribing its layout. Make the paragraph rhythm carry the explanation. Reserve visual emphasis for a change of idea. Avoid a page full of unrelated panels, identical numbered headings, persistent dashboards, badges, section recaps or progress labels. Put important information in the running text even when an illustration supports it.

| Type of book | Opening move | Visual language | What the reader eventually does |
|---|---|---|---|
| Illustrated introduction | A consequential choice, a surprising mistake or a small experiment | Recurring objects and characters with generous white space. Diagrams use measured geometry | Solve a similar problem under a changed condition |
| Adult technical book | A real task, symptom or trace with the outcome at stake | Quiet typography, minimal editorial art, named objects and a small reproducible trace | Predict an unfamiliar result and explain the failure boundary |
| Humanities or language | A short original passage, exchange or contrast in interpretation | Alternate close reading with original context. Give sources and translations their own voice | Make a defensible argument or revise a new passage |
| Advanced mathematical text | A conjecture or an example that strains the definition | Aligned notation, declared assumptions and a clean proof. Use space at the difficult inference | Prove, generalise or find a counterexample |

The provided engine handles prose, steps, glossary entries, story art, simple fraction displays and measured diagrams. For multiline proofs, code listings, complex tables or multilingual typesetting choose a capable compositor for that section and test the result. Never force an adult technical topic into a children's narrative.

## Plan a sequence, then test it

For the sample, the real opening question is whether either child would willingly exchange the two pieces. That makes equal length matter before any definition. The same ribbon becomes a measurement, a prediction, a deliberately unfair comparison and finally a distance on a line. The last scene returns to the original worry. Use a different plot or argument when the subject changes.

Build the cover, title page, contents, a short invitation, chapters, exercises, terms or references, worked answers and credits in reading order. Omit unused matter. Include named return routes from a prerequisite. A volume with many chapters may need an index and a source list. For every page ask what must be seen together and what benefit a page turn brings. Number and locate the answers only after pagination is stable.

Keep a visual continuity record. Track each object's owner, condition, colour, quantity, scale and time. Compare the text immediately before and after each illustration. Read captions in isolation and then read without the images. Commission separate art for atmosphere and measured drawings for explanation. Use a shared coordinate system, explicit units, labels and non-colour distinctions. Distinguish absolute quantity from proportion. Draw a diagram through code or a drawing program when the scale matters. Verify geometry numerically. An image model should not place mathematical ticks or determine relative sizes.

## Compact PDF for a phone

Use this layout by default for screen reading. The title, contents and introduction share space. Keep a constant 432 pt page width with 24 pt side margins and 13 pt Lora body type on 17.2 pt leading. Group text into readable units with a measured height. The compositor considers possible page endings and chooses breaks that balance the amount of material. Each page then ends shortly after its last content, with room for a return link and folio. Pages intentionally vary in height. Prefer fit-to-width scrolling in a PDF viewer.

Keep a heading with its first paragraph, art with its opening lines, a diagram with its caption, and a short exercise with all its choices. Ignore the fixed print turn markers. Let the next section or exercise continue within the available area. The sample uses 19 pages. The key begins on page 15. Those numbers are outcomes of the manuscript, never targets for a different book.

Check the gap between the last line of one page and the first line on the next. In this edition the last content should typically end about 33 pt above the bottom edge with 20 pt at the top of the next page. Confirm that navigation labels still work after recomposition. Inspect at phone width before delivery and adjust layout before considering a smaller type size. Page spacing injected between sheets by a viewer is outside the file.

## Optional print proof

The fixed print example is a 6 × 9 inch reading PDF. It uses 58 pt inside and 46 pt outside margins, 328 pt of text width and a 56 pt top margin. Body copy is Lora 11.8 pt on 17 pt leading. DM Sans carries navigation and captions. One dark ink, one warm accent and a restrained link colour are enough. Use comparable faces with appropriate script coverage and licensing. Make the leading and measure fit the reader and script. Check full lines rather than targeting a universal character count. The first paragraph is flush, subsequent ones have a modest indent. Keep units with values, and fractions aligned. No running title on openers. Use outer folios, mirrored margins and a linked table of contents.

A scene break belongs to the story. A print-only page turn belongs to the edition. Do not use empty paragraphs as spacing. Avoid orphans and widows, a heading at the foot of the page, clipped ascenders, a diagram separated from its label, a final page with one line, or an answer that straddles pages without a reason. If something overflows, edit the text or recompose the page. Keep the body size readable. The fixed print sample places two solutions per page. Let longer worked examples take the space they need. For commercial printing separately confirm cover, bleed, binding, colour, printer PDF requirements, rights and physical proof.

## Phone, tablet and desktop

Start from semantic reading order. Reflow content through one column. Keep the measure comfortable on desktop and give phone readers flexible side space. In a browser offer type controls, day or night reading, contents links, direct solution links and return links. Keep controls outside paragraphs. In EPUB use the reading system's type choices and native navigation. Do not rasterise a whole page to imitate a book. Keep the main story usable with scripts off. The browser quiz answer is practice feedback only.

Test near 320 CSS pixels, a wider size, enlarged text, long terms, narrow diagrams, keyboard focus and night mode. A native EPUB layout engine is one proof. Check actual target apps separately. Include a translated description and caption for meaningful diagrams. For RTL, localise navigation, confirm punctuation and numeric direction, test mixed-script lines and use a shaping-capable typesetter. Updating lang or dir by itself does not verify a particular script.

## Release decision

Record actual renders, open concerns, revisions, and what remains untested. If the text or art changes, reread the nearby pages, check the solution, run the affected reviews again and rebuild from the single manuscript. An unresolved mathematical error, missing answer or unreadable diagram blocks a finished label. A stylistic preference can be recorded for a later edition. Preserve previous editions.

## Design references

- Matthew Butterick on [line length](https://practicaltypography.com/line-length.html) and [line spacing](https://practicaltypography.com/line-spacing.html) informed the print defaults. They are starting points for Latin text.
- [BCcampus textbook outline](https://opentextbc.ca/selfpublishguide/chapter/textbook-outline/) informs scope and reading order.
- W3C [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) and [EPUB 3.3](https://www.w3.org/TR/epub-33/) guide the two screen editions. Their use does not constitute a compliance certification.
