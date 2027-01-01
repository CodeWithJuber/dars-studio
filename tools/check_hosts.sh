#!/usr/bin/env bash
# Install the plugin with each vendor's own CLI, in an empty home folder, and count the skills.
#
#   tools/check_hosts.sh FOLDER            versions this release was checked with
#   tools/check_hosts.sh FOLDER latest     newest published versions, to notice a format change
#
# FOLDER is the repository or an unpacked plugin zip. Needs Node 22.20 or later and network access to npm.
# Kimi Code needs a login and Cursor has no installer to run here, so neither is covered.
set -uo pipefail
plugin="$(cd "$1" && pwd)" || exit 2
mode="${2:-pinned}"
want="$(find "$plugin/skills" -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l | tr -d ' ')"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
export DISABLE_TELEMETRY=1 DO_NOT_TRACK=1
# A token that is wrong for a public clone makes some CLIs fail, and none of them needs one here.
unset GH_TOKEN GITHUB_TOKEN

version() { if [ "$mode" = latest ]; then echo latest; else echo "$1"; fi; }
step() { # label, command...
  local label="$1"; shift
  if "$@" >"$HOME/log" 2>&1 </dev/null; then echo "ok    $label"; else echo "FAIL  $label"; tail -n 30 "$HOME/log"; return 1; fi
}
check() { # label, folder to count skills in
  local got
  got="$(find -L "$2" -name SKILL.md 2>/dev/null | wc -l | tr -d ' ')"
  if [ "$got" = "$want" ]; then echo "ok    $1: $got skills"; else echo "FAIL  $1: $got skills, expected $want"; return 1; fi
}
agree() { yes 2>/dev/null | "$@"; local code="${PIPESTATUS[1]}"; return "$code"; } # answer the CLI's own prompt

claude() {
  local cli; cli="@anthropic-ai/claude-code@$(version 2.1.358)"
  step "Claude Code validate" npx --yes "$cli" plugin validate "$plugin" --strict &&
  step "Claude Code marketplace" npx --yes "$cli" plugin marketplace add "$plugin" &&
  step "Claude Code install" npx --yes "$cli" plugin install dars-studio@dars-studio &&
  check "Claude Code" "$HOME/.claude/plugins/cache"
}
codex() {
  local cli; cli="@openai/codex@$(version 0.180.0)"
  step "Codex marketplace" npx --yes "$cli" plugin marketplace add "$plugin" &&
  step "Codex install" npx --yes "$cli" plugin add dars-studio@dars-studio &&
  check "Codex" "$HOME/.codex/plugins/cache"
}
gemini() {
  local cli; cli="@google/gemini-cli@$(version 0.74.1)"
  step "Gemini CLI validate" npx --yes "$cli" extensions validate "$plugin" &&
  step "Gemini CLI install" agree npx --yes "$cli" extensions install "$plugin" --consent &&
  check "Gemini CLI" "$HOME/.gemini/extensions/dars-studio/skills"
}
copilot() {
  local cli; cli="@github/copilot@$(version 1.0.129)"
  step "Copilot CLI marketplace" npx --yes "$cli" plugin marketplace add "$plugin" &&
  step "Copilot CLI install" agree npx --yes "$cli" plugin install dars-studio@dars-studio || return 1
  # From a local folder Copilot reads the plugin in place, so there is no copy to count. It reports the number itself.
  if grep -q "Installed $want skills" "$HOME/log"; then echo "ok    Copilot CLI: $want skills"
  else echo "FAIL  Copilot CLI: did not report $want skills"; cat "$HOME/log"; return 1; fi
}
qwen() {
  local cli; cli="@qwen-code/qwen-code@$(version 0.36.0)"
  step "Qwen Code install" agree npx --yes "$cli" extensions install "$plugin" &&
  check "Qwen Code" "$HOME/.qwen/extensions/dars-studio/skills"
}
skills() {
  step "skills CLI install" npx --yes "skills@$(version 1.13.1)" add "$plugin" --all --no-telemetry &&
  check "skills CLI" "$PWD/.agents/skills"
}

# Each vendor gets its own home and folder, so they can run at the same time.
declare -A job
for host in claude codex gemini copilot qwen skills; do
  mkdir -p "$work/$host/project"
  ( export HOME="$work/$host" npm_config_cache="$work/$host/npm"; cd "$HOME/project" && git init -q . && "$host" ) >"$work/$host.out" 2>&1 &
  job[$host]=$!
done
failed=0
for host in claude codex gemini copilot qwen skills; do
  wait "${job[$host]}" || failed=1
  cat "$work/$host.out"
done
exit "$failed"
