# prune-agent-context

A zero-dependency, single-file agent skill (`SKILL.md` only) that audits the agent-facing text in a repo, replaces as much of it as possible with executable checks, and then proves by experiment which of the remaining text earns its context window. It covers `AGENTS.md`, `CLAUDE.md`, skills, cursor rules, steering, and architecture and spec docs.

## What it does

1. **Inventory.** Lists every doc, rule and skill file with its byte size. Classifies each claim as one of:
   - *restates code or types*, which is deleted
   - *mechanically enforceable*, which becomes a lint, type, typed API or test, and then the prose is deleted
   - *irreducible judgment*, which is kept only if concise
2. **Prune and enforce.** Moves enforceable rules into CI, lints and tests first, proving each check goes red on a violation. Then deletes the dead prose and shrinks the root instructions to what no check can catch.
3. **Blinded ablation eval.** Picks 1 or 2 real tasks with an objective rubric and stress tests. Pre-registers a prune rule, then runs 3 fresh, isolated replicates per condition on commits that differ only in text:
   - A: full current text
   - B: domain-only
   - C: minimal root instructions only

   Transcripts are audited for leaks and for which files were opened versus only loaded into the prompt. Blinded diffs are graded by automated probes and a judge from a different model family.
4. **Report and prune.** Reports:
   - the scorecard
   - docs never opened
   - where extra text helped or hurt

   Then deletes everything that fails the prune rule, and turns recurring failure modes into tests or lints, never new prose.

## Example result

On a production monorepo with about 1.6 MB of agent-facing text in 97 files, with 2 tasks, 3 replicates each, and a pre-registered 2-point margin:

| Condition | Median composite (of 100) |
|---|---:|
| A, full text | 77.5 |
| B, domain-only | 82.0 |
| C, minimal | 78.5 |

B beat C by 3.5 points, and A did not beat B, so B (domain-only) won and the bloated full set was pruned. The transcript audit showed workers opened almost none of the docs on purpose.

## Install

Install with the [Agent Skills CLI](https://github.com/vercel-labs/skills) — zero dependencies, no scripts, works on any OS and agent:

```sh
# Install into this project (auto-detects Claude Code, Cursor, Codex, Kiro, Windsurf, etc.)
npx skills add Ajaneeshwar/prune-agent-context

# Install globally for all projects
npx skills add Ajaneeshwar/prune-agent-context -g

# Inspect available skills before installing
npx skills add Ajaneeshwar/prune-agent-context --list
```

Manual single-file copy fallback:

```sh
cp -r skills/prune-agent-context ~/.agents/skills/
```

Then ask your agent to "prune the agent context in this repo", or invoke `prune-agent-context` by name.

## Requirements

- A git repo, and a coding agent that can run sub-agents or separate sessions in isolated checkouts.
- Two models: a worker, and a judge from a different family.
- No Python or Bash dependency — the skill installs as a single `SKILL.md` file.

## Cost

With 2 tasks, a full run is 18 worker sessions and 2 judge sessions. Use a cheaper worker model, and run in waves if your provider rate-limits.

## Layout

| Path | Purpose |
|---|---|
| [skills/prune-agent-context/SKILL.md](skills/prune-agent-context/SKILL.md) | The complete single-file skill (frontmatter, 4 phases, completion gates, and guardrails). |
| [tests/test_skill_spec.py](tests/test_skill_spec.py) | Validates `agentskills.io` frontmatter, markdown links, single-file packaging, and leak checks. |

## License

[MIT](LICENSE)
