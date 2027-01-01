# Dars Studio

[![CI](https://github.com/CodeWithJuber/dars-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/CodeWithJuber/dars-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Learn a subject in your own language, starting from the first step you are missing.** Dars Studio gives your AI agent a tutor, a prerequisite map, practice with full solutions, honest checks, and a book builder that makes PDF, EPUB and HTML.

![Four pages from a sample book in Roman Hinglish: two measured bar diagrams, a number line, and worked solutions](docs/sample-pages.png)

*Pages from the sample book on fractions. [Open the PDF](docs/sample-book.pdf).*

## Quick start

| You use | Do this |
|---|---|
| **Claude Code** | `/plugin install dars-studio --marketplace CodeWithJuber/dars-studio` |
| **Another coding agent** (Cursor, OpenCode, Kiro and about 50 more) | `npx skills add CodeWithJuber/dars-studio --skill '*'` |
| **A chat app** (ChatGPT, Gemini, Claude) | Upload a zip, see [all install routes](#all-install-routes) |

Then ask in your own words.

> Mujhe fractions Roman Hinglish mein zero se sikhao. Ek waqt mein ek hi baat.

> Teach me how a browser loads a page. Let me test out of what I know.

> Make a short illustrated textbook about fractions in Roman Hinglish, as PDF, EPUB and HTML, with solutions at the back.

> Test me on what we did last time. Here is my checkpoint file.

Most agents pick the right skill from your request. To name one yourself use `/dars-studio:teach-topic` in Claude Code, `$teach-topic` in Codex, or ask for the skill by name elsewhere.

## Who it is for

- **Learners** who get lost because an explanation skips a step, or who want to learn in Hinglish, Hindi, Urdu, English or another language.
- **Teachers and writers** who want a lesson or book with real practice, sources and a separate answer key.

An ordinary chat answer explains the topic. Dars Studio also does these things.

- It finds the missing prerequisite, teaches it as its own short lesson, and returns to the exact step where you were stuck.
- It changes the explanation when one fails, instead of saying it again.
- It asks you to use the idea on a new problem before calling it understood, and checks again later before calling it mastered.
- It names what was not checked. A draft that only the AI itself reviewed is labelled that way.

How far it can go depends on your agent: live research needs web access, independent review needs separate sessions, and book files need a place to run scripts. It is a teaching aid. It does not grade, certify or replace a teacher, and it can be wrong.

## Good to know before you start

**A Quran-informed review is on by default for books and deep courses.** It is one reviewer that looks at how the lesson treats the learner: clear reasons, honest limits, no belittling. It adds no religious text to your lesson unless you ask, and it is never used as proof of a fact. Your agent tells you before it first runs. To turn it off, say:

> Skip the Quranic review.

**Reviews come in three sizes.** Ordinary teaching gets a self-check. A lesson for other people gets three separate AI readers. A book or deep course adds specialists, which takes many sessions and more of your usage. You can ask for a smaller or larger review, and the agent says which one ran. See [review tiers](skills/review-lesson/references/tiers.md).

**Nothing is collected.** The package has no server, account, tracking, scheduled task or stored learner profile. The helpers work offline. If you keep a [checkpoint](skills/check-learning/references/checkpoint.md) for later review, it is a file you hold. Course files you save can contain your choices, including the `quran` setting, so look before you share one. Your AI agent has its own privacy terms.

## The skills

It is one folder of 13 [Agent Skills](https://agentskills.io) that link to each other, so install them together.

| Skill | Role | What it does |
|---|---|---|
| [teach-topic](skills/teach-topic/SKILL.md) | Tutor | Start or resume any subject in the learner's language. |
| [master-a-topic](skills/master-a-topic/SKILL.md) | Deep study | Rebuild a concept and close its hidden prerequisite gaps. |
| [map-prerequisites](skills/map-prerequisites/SKILL.md) | Curriculum planner | Find the smallest missing foundation and keep a route back. |
| [research-topic](skills/research-topic/SKILL.md) | Research editor | Trace origins and inspect current evidence. |
| [design-exercises](skills/design-exercises/SKILL.md) | Exercise author | Write deep practice and a separate, complete solution key. |
| [check-learning](skills/check-learning/SKILL.md) | Learning assessor | Distinguish independent work from practice and help. |
| [verify-material](skills/verify-material/SKILL.md) | Verifier | Check claims, reasoning, solutions and ethical framing. |
| [review-lesson](skills/review-lesson/SKILL.md) | Review editor | Run three reader checks, repair and recheck a lesson. |
| [read-beginner](skills/read-beginner/SKILL.md) | Beginner reader | Started by review-lesson only. Find the first unexplained word, symbol or missing step. |
| [read-intermediate](skills/read-intermediate/SKILL.md) | Intermediate reader | Started by review-lesson only. Test transfer to a new situation and identify useful hints. |
| [read-advanced](skills/read-advanced/SKILL.md) | Advanced reader | Started by review-lesson only. Check exceptions, limits, assumptions and diagram accuracy. |
| [specialist-review](skills/specialist-review/SKILL.md) | Specialist review | Check intuition, teaching, evidence and transfer. |
| [write-book](skills/write-book/SKILL.md) | Book editor | Write and typeset illustrated digital and print textbooks. |

The [routing guide](skills/teach-topic/references/routing.md) says which skill goes first and explains the words used. For books see the [build guide](skills/write-book/references/format.md).

## All install routes

Every route installs the same `skills` folder.

| Agent | How to install |
|---|---|
| **Claude Code** | `/plugin install dars-studio --marketplace CodeWithJuber/dars-studio` |
| **Claude app** (claude.ai, Desktop, Cowork) | Customize > Plugins > Add > Add marketplace, enter `CodeWithJuber/dars-studio`. Or Add > Upload plugin with the plugin zip. |
| **Codex CLI** and the ChatGPT desktop app | `codex plugin marketplace add CodeWithJuber/dars-studio` then `codex plugin add dars-studio@dars-studio` |
| **ChatGPT** (web) | Plugins > Add ZIP file, choose the plugin zip |
| **Gemini CLI** | `gemini extensions install https://github.com/CodeWithJuber/dars-studio` |
| **Antigravity** (app and CLI) | `agy plugin install https://github.com/CodeWithJuber/dars-studio` |
| **Gemini app** | Customize > Skills > Create > Upload, choose the Gemini app zip. It is one skill named `dars-studio` that holds all 13 workflows. The book typesetter and the Node helpers do not run there. |
| **Kimi Code CLI** | `/plugins install https://github.com/CodeWithJuber/dars-studio` inside Kimi. Or, as plain skills, `npx skills add CodeWithJuber/dars-studio --skill '*' --agent kimi-code-cli` |
| **Kimi app** (Kimi Work) | Plugin Builder, import the repository link `https://github.com/CodeWithJuber/dars-studio` |
| **GitHub Copilot CLI** | `copilot plugin marketplace add CodeWithJuber/dars-studio` then `copilot plugin install dars-studio@dars-studio` |
| **Qwen Code** | `qwen extensions install https://github.com/CodeWithJuber/dars-studio` |
| **Cursor, OpenCode, Kiro, Windsurf, Amp, Goose, Cline and about 50 more** | `npx skills add CodeWithJuber/dars-studio --skill '*'` and pick your agents, or add `--all` for every agent |
| **Any chat assistant without skills** | From the chat zip, paste `dars-studio-instructions.md` as the instructions and attach the two knowledge files beside it |

Each [release](https://github.com/CodeWithJuber/dars-studio/releases) carries three downloads and a `SHA256SUMS` file. To make them yourself run `python3 tools/package.py build`, which writes them to `dist/`.

| Download | Contents |
|---|---|
| `dars-studio-<version>.zip` | The plugin zip: the whole plugin with every manifest |
| `dars-studio-gemini-app-<version>.zip` | The Gemini app zip: one skill with the 13 workflows inside, limited to the file types the Gemini app accepts |
| `dars-studio-chat-<version>.zip` | The chat zip: one instructions file and two knowledge files, as plain text |

### Requirements

The skills need nothing beyond the agent. These are optional.

| For | You need |
|---|---|
| The planning, review and checkpoint helpers | Node 20 or later |
| HTML and EPUB books | Python 3.10 or later |
| PDF books | The above and `python3 -m pip install -r skills/write-book/requirements.txt` |
| Scanning an existing PDF for first uses of a term | PyMuPDF, from `python3 -m pip install pymupdf` |
| Installing with `npx skills` | Node 22.20 or later |

The supplied PDF fonts cover Latin scripts. Devanagari, Arabic and other scripts work in teaching, HTML and EPUB, and need another PDF typesetter.

### Update or remove

| Agent | Update | Remove |
|---|---|---|
| Claude Code | `claude plugin marketplace update dars-studio` then `claude plugin update dars-studio@dars-studio` | `claude plugin uninstall dars-studio@dars-studio` |
| Codex CLI | `codex plugin marketplace upgrade dars-studio` then `codex plugin add dars-studio@dars-studio` | `codex plugin remove dars-studio@dars-studio` |
| Gemini CLI | `gemini extensions update dars-studio` | `gemini extensions uninstall dars-studio` |
| Qwen Code | `qwen extensions update dars-studio` | `qwen extensions uninstall dars-studio` |
| Copilot CLI | `copilot plugin update dars-studio@dars-studio` | `copilot plugin uninstall dars-studio@dars-studio` |
| `npx skills` | `npx skills update` | `npx skills remove` and pick the 13 skills |
| A chat app | Upload the new zip | Remove it where you added it |

### If something goes wrong

- **Links inside a skill do not open.** One skill was installed alone. Install all 13.
- **An install from GitHub says "bad credentials".** Some agents, Qwen Code among them, send the `GITHUB_TOKEN` or `GH_TOKEN` from your shell. An expired one fails even for a public repository. Unset it and try again.
- **"ReportLab is not installed".** Only PDFs need it. Run the `pip` line above, or ask for HTML and EPUB.
- **The book builder names a field and stops.** Fix or remove that field in the manuscript. It never overwrites a file, so choose a new output name each time.
- **The agent claims a review that you did not see.** Ask it which tier ran and in how many sessions. Then [tell us](https://github.com/CodeWithJuber/dars-studio/issues/new/choose).

### What was checked

On 2027-01-01 the plugin was installed with the real CLIs, each in an empty home folder. Each one listed the 13 skills. No lesson was run inside these agents, so this covers installing and loading, not teaching.

| Agent | Version | Result |
|---|---|---|
| Claude Code | 2.1.358 | `claude plugin validate --strict` passes. Marketplace add and install work. |
| Codex CLI | 0.180.0 | Marketplace add and `plugin add` work. |
| Gemini CLI | 0.74.1 | `extensions validate` passes. Install works and loads `GEMINI.md`. |
| GitHub Copilot CLI | 1.0.129 | Marketplace add and install work. |
| Qwen Code | 0.36.0 | Install works. |
| `skills` CLI | 1.13.1 | Installs to `.agents/skills`. |

Version 0.12.0 was also installed from this GitHub repository with the same six tools. [CI](.github/workflows/ci.yml) repeats the install from the built zip for every change, and weekly with the newest version of each tool.

The other rows follow each vendor's documentation and were not run. The Claude app, ChatGPT on the web, Antigravity, the Gemini app, the Kimi app and Kimi Code need a signed-in account. Cursor has no installer that could be run here, so for Cursor the `npx skills` route is the tested one.

## Contribute

A lesson that failed you is the most useful report. [Tell us where it broke](https://github.com/CodeWithJuber/dars-studio/issues/new/choose). To change the code or the skills see [CONTRIBUTING.md](CONTRIBUTING.md). Past changes are in [CHANGELOG.md](CHANGELOG.md).

`plugin.json` is the only manifest to edit. It follows the vendor-neutral [Agent Plugins](https://agent-plugins.org) format, and `python3 tools/package.py sync` writes the others.

| File | Read by |
|---|---|
| `plugin.json` | ChatGPT and Codex, Antigravity, and other Agent Plugins clients |
| `.claude-plugin/plugin.json` | Claude Code and the Claude app |
| `.claude-plugin/marketplace.json` | Claude Code, Codex, GitHub Copilot CLI and Qwen Code, as a one-plugin marketplace |
| `.codex-plugin/plugin.json` | Codex versions that predate the root manifest |
| `.agents/plugins/marketplace.json` | Codex and the ChatGPT desktop app |
| `gemini-extension.json` and `GEMINI.md` | Gemini CLI and Qwen Code |
| `.kimi-plugin/plugin.json` | Kimi Code CLI |
| `.cursor-plugin/plugin.json` and `.cursor-plugin/marketplace.json` | Cursor, for a plugin imported from the repository (not tested, see above) |
| `skills/*/agents/openai.yaml` | Codex and ChatGPT, for each skill's display name |

## Licence

Made by Zubair Shaikh, [CodeWithJuber](https://github.com/CodeWithJuber) on GitHub. The code and skills are under the [MIT licence](LICENSE). The Lora and DM Sans fonts are under the SIL Open Font License. The sample story pictures were made with an AI tool and are not covered by the MIT licence. [SOURCES.md](skills/write-book/assets/SOURCES.md) has the details. Books you make are yours, with your own pictures and byline.
