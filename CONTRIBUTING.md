# Contributing

The most useful report is a lesson that failed a real learner. [Open one](https://github.com/CodeWithJuber/dars-studio/issues/new/choose) with the exact step where it broke. Leave out names and private files.

## Set up

You need Python 3.10 or later and Node 20 or later. The PDF tests also need the packages in `skills/write-book/requirements.txt`. The vendor check needs Node 22.20 or later.

```sh
python3 -m pip install -r skills/write-book/requirements.txt
python3 tools/test_all.py
```

`test_all.py` finds every `*.test.mjs` and `test_*.py` by itself. Put a new test beside the script it tests.

## Change something

- **A skill.** Edit its `SKILL.md`. The description must say when to use it and when not to. Then run `python3 tools/package.py sync`, which copies the description into the role list.
- **A manifest.** Edit `plugin.json` only and run `sync`. The vendor files are generated.
- **A new skill.** Add it to the README table, `GEMINI.md`, `skills/teach-topic/references/roles.json` and give it an `agents/openai.yaml`. `package.py check` names anything you missed.
- **A helper script.** It must work offline, refuse bad input with one `error:` line, and never overwrite a file. Add a test that fails without your change.
- **An image or font.** Add its maker, date and terms to [SOURCES.md](skills/write-book/assets/SOURCES.md).

Teaching claims need a source, and the note must say what the source does not show. See [learning evidence](skills/teach-topic/references/learning-evidence.md).

## Before a pull request

```sh
python3 tools/test_all.py
tools/check_hosts.sh .        # optional, installs the plugin with six vendor CLIs in empty home folders
```

## Release

Set `version` in `plugin.json`, run `sync`, add the changes to [CHANGELOG.md](CHANGELOG.md) and merge. Then start the release in one of two ways:

- On GitHub open **Actions → CI → Run workflow**, keep the `main` branch, tick the release box and run it. CI creates the tag itself.
- Or push a tag such as `v0.13.0` that matches `version`.

CI tests the code, installs the built zip with the vendor CLIs, and only then publishes the zips with checksums and a build attestation. Keep more than one zip on a release: Gemini CLI installs a release's only file as the extension.

By contributing you agree that your work is released under the [MIT licence](LICENSE).
