# Manuscript and export guide for edition 2

From the write-book directory run the following on a trusted local copy using Python 3.10 or newer. Choose a new basename each time. Script paths are resolved from the plugin, so keep its assets directory together.

| Output or helper | Needs beyond the standard library |
|---|---|
| HTML and EPUB from book.py, and every check script | nothing |
| PDF from paper.py, with or without `--print`, and from printbook.py | ReportLab |
| Tagged PDF from `Structure.finish` in edition.py | pypdf |

Install both with `python3 -m pip install -r requirements.txt` from the write-book directory. [requirements.txt](../requirements.txt) states the accepted versions.

```sh
python3 scripts/book.py references/example.json ./reading-copy
python3 scripts/paper.py references/example.json ./reading-copy.pdf
python3 scripts/book.py references/writing.json ./writing-copy
python3 scripts/paper.py references/example.json ./print-copy.pdf --print
```

The first command writes a self-contained HTML reader and a reflowable EPUB with native contents and a local cover when supplied. The second builds a compact PDF with bookmarks, cross-links and folios. The third is a different subject, without illustrated story assets. The last command selects the optional fixed-size 6 × 9 inch print composition. Keep both [the compact compositor](../scripts/paper.py) and [the shared print helpers](../scripts/printbook.py) beside each other. Use the example filenames for testing. Start a new source file for a real title.

## Input, errors and repeatable builds

Manuscripts are UTF-8 JSON of at most 20 MB and 100 levels of nesting. Every object accepts only the fields named in this guide and in the two examples. A missing, mistyped or unknown field stops the build and is named by its path, such as `chapters[2].blocks[5].hint`. The three command-line builders write `error: ...` to standard error and exit with status 2 for bad input, an existing output file or a missing package. No builder overwrites a file.

The same source gives the same HTML and EPUB bytes. The EPUB modification time is `SOURCE_DATE_EPOCH` when set, otherwise the optional `date` field (YYYY-MM-DD), otherwise 1980-01-01.

The HTML reader carries a Content-Security-Policy that allows only its own embedded style, script, fonts and images. Editing the built page by hand blocks the edited style or script. Rebuild from the source.

## UTF-8 JSON contract

Use [example.json](example.json) for the full structure. Supply unique lowercase id, title, subtitle, author, lang (BCP 47), dir (ltr or rtl), ui strings and an ordered chapters array. Replace the ui translations, especially navigation, accessibility labels, hints and solutions. Text fields are plain text. Localise all user-facing content and use a short running title in shortTitle if necessary. Optional fields include date, shortTitle, series, edition, colophon, prefaceTitle with preface paragraphs, keyIntro, marking, credits and answersPerPage. Use a new publication ID after changing the assessment order.

A cover or a chapter art entry contains file and alt. Use a simple .jpg or .png filename inside assets/art. Provide a portrait 2 to 3 cover with matching title and byline. Chapter illustrations work best at about 2 to 1 with white edges. Check the pixel size and crop at reading size. Use the example images only with the corresponding story. Place original authorised illustrations for another subject in a local working copy. Readers run with no external image or font calls.

The compact PDF uses measured paragraphs and variable page heights for scroll reading. The turn, newPracticePage and answersPerPage controls apply only with `--print`. A practiceSplit keeps the second heading in both designs.\n\nEach chapter has id, title, kind and blocks. Optional summary appears in the printed contents. Use practiceTitle and practiceIntro for a natural transition, newPracticePage for a planned print page break and practiceSplit with practiceNext for a second group. A chapter can carry a shortTitle for running heads.

| Block type | Content |
|---|---|
| p, h, note, quote | Plain text under text. Use h for genuine subheads |
| turn | Print-only page turn. Omit text. Do not insert mechanical turns in flowing prose |
| ornament | An intentional scene break |
| equation | text with simple inline arithmetic. Integer fractions get stacked in PDF and HTML. EPUB retains slash notation |
| steps | items containing ordered short strings |
| terms | items containing term and definition pairs |
| source | text and url, a full https URL without credentials |
| link | text and to referencing another chapter id |
| figure | kind, alt and caption. Use bars plus rows for custom data. See below |
| quiz or task | A continuous practice group at the end of the chapter |

For proportional bars write `"rows": [["X",[2,4]],["Y",[3,3]]]`. Each row label is at most five characters. One to five rows with one to nine positive segments are accepted if their values fit the plot. The longest total sets the common scale. The first segment is highlighted. Put units in the caption. Presets unequal, shares, changed, line and equiv have fixed data specific to this story. Review [diagrams.py](../scripts/diagrams.py) before using any preset. Extend the scene functions with tested shapes for other diagrams.

## Questions and solutions

Use subtopic for each small teaching unit, topic for the end of a complete topic, and reference only for non-teaching material. A subtopic needs at least two questions including an open diagnose, transfer, boundary, create or defend task. A topic must include at least one task for each of the eight skills in [the exercise guide](../../design-exercises/SKILL.md). Every question has question, hint, steps with two or more items, trap, check and credit. An optional back targets a review chapter in the screen editions.

A task also needs label, skill and answer. A quiz has choices, a zero-based correct integer, why and an optional neutral label. Check the answer independently. Avoid accidental clues in headings. HTML offers local multiple-choice feedback and expandable hints. EPUB links hints to the back. The paper sample gives hints for each short pair or places cumulative hints before the solutions. The answer appendix follows all questions. This is a study aid. It does not grade essays or secure an exam.

## Limits

[writing.json](writing.json) demonstrates open-ended answers in English. Test the chosen language and script with actual readers. The PDF script is limited to the supplied Latin fonts. An unsupported script or RTL needs another print engine with proper shaping. Keep the HTML and EPUB available and inspect them independently. Inspect long titles, labels, captions and solution breaks by eye. Use [EPUBCheck](https://www.w3.org/publishing/epubcheck/) and [EPUB accessibility guidance](https://www.w3.org/TR/epub-a11y-11/) before distribution. The build itself does not certify compliance.

For full textbooks apply the [whole-volume workflow](volume.md) first. The fixed-page workflow adds explicit logical structure, alternate text and a final verification pass.
