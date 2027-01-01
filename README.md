# Dars Studio

Learn any subject from its origins to current research, then turn it into a typeset book. Dars Studio finds the first missing step, teaches every hidden prerequisite as its own linked lesson, checks the draft with independent readers and specialists, and builds PDF, EPUB and HTML editions in your language.

It is one folder of 13 [Agent Skills](https://agentskills.io) with a manifest for each agent, so the same plugin installs in Claude, ChatGPT and Codex, Gemini, Kimi and most other AI agents.

## Install

Pick your agent. Every route installs the same `skills` folder.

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

Each [release](https://github.com/CodeWithJuber/dars-studio/releases) carries three downloads. To make them yourself run `python3 tools/package.py build`, which writes them to `dist/`.

| Download | Contents |
|---|---|
| `dars-studio-<version>.zip` | The plugin zip: the whole plugin with every manifest |
| `dars-studio-gemini-app-<version>.zip` | The Gemini app zip: one skill with the 13 workflows inside, limited to the file types the Gemini app accepts |
| `dars-studio-chat-<version>.zip` | The chat zip: one instructions file and two knowledge files, as plain text |

`npx skills` needs Node 22.20 or later.

Install all 13 skills together. They link to each other by relative path, so a single skill on its own has dead links.

### What was checked

These installs were run on 2027-01-01 against the real CLIs, each in an empty home folder and from a local copy of this repository. All of them listed the 13 skills. No lesson was run inside any of these agents, so the check covers installing and loading, not teaching.

| Agent | Version | Result |
|---|---|---|
| Claude Code | 2.1.358 | `claude plugin validate --strict` passes. Marketplace add and install work. |
| Codex CLI | 0.180.0 | Marketplace add and `plugin add` work. |
| Gemini CLI | 0.74.1 | `extensions validate` passes. Install works and loads `GEMINI.md`. |
| GitHub Copilot CLI | 1.0.129 | Marketplace add and install work. |
| Qwen Code | 0.36.0 | Install works. |
| `skills` CLI | 1.13.1 | Installs to `.agents/skills`. The plugin's tests pass from there. |

The commands in the table read the default branch, so they work once the plugin is on `main`.

The other rows follow each vendor's documentation and were not run: the Claude app, ChatGPT on the web, Antigravity, the Gemini app and the Kimi app need a signed-in account. The single Gemini app skill is built from Google's published rules for skill uploads and has not been uploaded. The Kimi Code CLI manifest follows the format that Kimi Code 2.9.1 reads, but the install itself needs a Kimi login and was not run. Cursor could not be installed here either: the `npx skills` route in the table is the tested one, and the two `.cursor-plugin` files follow Cursor's documented format for importing a plugin from a repository.

## Use

Give a topic and a language. The first response can be a lesson, a prerequisite map, deep practice, an editorial review or a typeset book.

> Dars Studio, mujhe maths Roman Hinglish mein zero se sikhao. Har subtopic par beginner, intermediate aur advanced readers se review karao. Sawaal pehle rakho aur saare hal aakhir mein do.

> Teach me how a browser loads a page. Let me test out of familiar material. Use a new problem to check my explanation.

> Write a compact illustrated textbook about fractions in Roman Hinglish. Give me a mobile PDF, EPUB and HTML with worked solutions at the back.

Most agents pick the right skill from your request. To name one yourself use `/dars-studio:teach-topic` in Claude Code, `$teach-topic` in Codex, or ask for the skill by name elsewhere.

## The skills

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
| [read-beginner](skills/read-beginner/SKILL.md) | Beginner reader | Find the first unexplained word, symbol or missing step. |
| [read-intermediate](skills/read-intermediate/SKILL.md) | Intermediate reader | Test transfer to a new situation and identify useful hints. |
| [read-advanced](skills/read-advanced/SKILL.md) | Advanced reader | Check exceptions, limits, assumptions and diagram accuracy. |
| [specialist-review](skills/specialist-review/SKILL.md) | Specialist review | Check intuition, teaching, evidence and transfer. |
| [write-book](skills/write-book/SKILL.md) | Book editor | Write and typeset illustrated digital and print textbooks. |

Start with [the tutor](skills/teach-topic/SKILL.md), [all workflows](skills/teach-topic/references/roles.json) or [the book editor](skills/write-book/SKILL.md). The [routing guide](skills/teach-topic/references/routing.md) explains the different modes. For editions use the [build guide](skills/write-book/references/format.md). Keep the folder structure intact.

## Requirements

The skills themselves need nothing beyond the agent. The helpers are optional.

- Node 20 or later runs the graph, research and review helpers.
- Python 3.10 or later builds HTML and EPUB. The PDF helpers also use ReportLab and the supplied Latin fonts.
- Live research, separate reviewer sessions and file exports depend on what the host agent offers. In a host with one context the skills keep teaching and mark independent review as pending.

This package has no scheduled tasks, credentials, model provider dependency, hosted endpoint or persistent learner profile.

## Develop

`plugin.json` at the root is the only manifest to edit. It follows the vendor-neutral [Agent Plugins](https://agent-plugins.org) format, and the other manifests are generated from it.

```sh
python3 tools/package.py sync     # rewrite the Claude, Codex, Gemini, Kimi and Cursor manifests and the roles.json version from plugin.json
python3 tools/package.py check    # manifests in step, skill limits, every link between skills resolves
python3 tools/package.py build    # the three release zips, written to dist/
```

| File | Read by |
|---|---|
| `plugin.json` | ChatGPT and Codex, Antigravity, and other Agent Plugins clients |
| `.claude-plugin/plugin.json` | Claude Code and the Claude app |
| `.claude-plugin/marketplace.json` | Claude Code, Codex, GitHub Copilot CLI and Qwen Code, as a one-plugin marketplace |
| `.codex-plugin/plugin.json` | Codex versions that predate the root manifest |
| `.agents/plugins/marketplace.json` | Codex and the ChatGPT desktop app |
| `gemini-extension.json` and `GEMINI.md` | Gemini CLI and Qwen Code |
| `.kimi-plugin/plugin.json` | Kimi Code CLI |
| `.cursor-plugin/plugin.json` and `.cursor-plugin/marketplace.json` | Cursor, for a plugin imported from the repository (not tested, see below) |
| `skills/*/agents/openai.yaml` | Codex and ChatGPT, for each skill's display name |

Run the tests from this folder.

```sh
node --test skills/*/references/*.test.mjs skills/*/scripts/*.test.mjs
python3 -B skills/master-a-topic/scripts/test_scan.py
python3 -B skills/verify-material/scripts/test_audit_items.py
python3 -B skills/verify-material/scripts/test_notation.py
python3 -B tools/test_package.py
```

To release, change `version` in `plugin.json`, run `sync`, commit, and push a tag such as `v0.12.1`. The workflow in `.github/workflows/ci.yml` runs the tests, builds the zips and attaches them to the release. Keep more than one zip on a release: Gemini CLI installs a release's only file as the extension.

## Notes on 0.12.0

Use [whole-manuscript verification](skills/verify-material/references/integrity.md) for item-level review, notation checks, review invalidation and independent retests. The new Python tools run offline. All teaching materials, evidence and model dispatch remain with the host.

Begin with the actual question or object. Each essential detour has its own lesson and evidence and returns to the exact parent step. If the learner says the explanation failed, change the demonstration and reopen that dependency. Keep the person's actual progress separate from the quality of the draft.

- [Input and source choices](skills/teach-topic/references/inputs.md) and [how to repair an explanation](skills/teach-topic/references/repair.md)
- [Teaching evidence](skills/teach-topic/references/learning-evidence.md) and [ethical design choices](skills/teach-topic/references/principles.md)
- [Build a linked route](skills/map-prerequisites/references/routes.md) with [worked examples](skills/map-prerequisites/references/examples.md)
- [Independent reader handoff](skills/review-lesson/references/independent.md) for hosts providing isolated reviewers and a separate verification step

The legacy gate and callbacks still accept feedback. A plain mode or isolation flag no longer produces editorial approval. Use reviewIndependent with host receipts for a verified automated round. For a host with only one context, continue teaching and mark separate review pending.

Three dedicated reader roles check a learner-facing draft. The [portable bridge](skills/review-lesson/references/bridge.mjs) takes host-provided callbacks. Give each reader a fresh context without the key. When the host only offers a single model context, identify that limitation. AI feedback alone cannot establish human learning.

The sample story illustrations belong to the example. The geometry is computed from data. Lora and DM Sans include their OFL notices in the book assets. Use your own byline and licensed art when publishing a new book. The regular PDF uses compact scrolling pages. The `--print` option retains fixed-size pages.

## Earlier releases

**0.11, deep study.**

- Start with [master a topic](skills/master-a-topic/SKILL.md). Reconcile learner goals, an independent field inventory and actual first uses. Each lesson covers need, history, earlier alternatives, intuitive reconstruction, visual reasoning, failure conditions, worked decisions and transfer. See [five repair examples](skills/master-a-topic/references/repairs.md).
- Use [the researcher](skills/research-topic/SKILL.md) to check historical context, current primary work, expert objections and teaching resources. Resolve today's date for every live course.
- Run [the resumable route](skills/map-prerequisites/references/walk.md) for a deep detour. The simple planner now walks the whole supplied map by default. Explicit small windows remain previews.
- Use the [specialist coordinator](skills/specialist-review/SKILL.md). This private edition requests 15 teaching briefs including a Quranic design reflection, configurable to 14 when excluded. The three independent readers and verifier remain separate. A job request does not prove the host ran it.
- Try the [working commands](skills/master-a-topic/references/commands.md) for a Roman Hinglish mathematics example, an English historical interpretation and an edition scan. The two draft examples deliberately make no claim of completed research or learner mastery. The dated tiling research record illustrates partial source coverage.

**0.9** adds [concept histories and independent review](skills/write-book/references/concept-history.md). It joins sources, conditions, visual explanations, proof routes and checked answers to the pages students actually receive. A separate check tracks three blind reader roles and their revisions.

**0.8** adds [proof-based books](skills/write-book/references/proofs.md). It tracks dependencies and hard problems, checks printed routes and distinguishes a mathematical proof from a model assumption or a numerical check.

**0.7** adds [series editing](skills/write-book/references/series.md) and checks for progression, practice, definitions, diagrams and edition claims.

**0.6** adds [a final publication pass](skills/write-book/references/release-pass.md) with print and digital checks, arithmetic practice generators and verified course labels.

**0.5** adds [course checks](skills/write-book/references/course-pass.md), delayed practice, two-step support, measured reading routes and nested PDF table and list tags. Import check_course and Structure from edition.py when composing a full course.

**0.4** adds a [whole-book editorial pass](skills/write-book/references/volume.md), practice and routing checks, plus optional tagged PDF support for custom ReportLab compositions using pypdf 6. The standalone examples retain their original formats.
