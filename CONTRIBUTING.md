# Conventions for skills in this repo

Every skill lives in `skills/<name>/` and is loadable by Claude Code (plugin or `~/.claude/skills`) and by any
agent that reads the open Agent Skills format.

```
skills/<name>/
  SKILL.md            # required. YAML frontmatter + agent-facing instructions
  references/*.md     # deeper material the agent opens only when needed (progressive disclosure)
  examples/           # small, complete, runnable examples (the agent copies/adapts these)
  templates/          # starting files the agent should copy (optional)
  scripts/            # helper scripts; scripts/verify.sh re-renders every example (if the skill is runnable)
```

## SKILL.md
- Frontmatter: `name` (= directory name, kebab-case, <= 64 chars) and `description` (<= 1024 chars,
  third person, says WHAT it does and WHEN to use it, with trigger words users actually say, e.g.
  "generative art", "shader", "flow field", "projection mapping", Korean terms welcome).
- Body: English, imperative, concise (aim < 300 lines). Order: when to use / quick start / workflow /
  core patterns / gotchas / where to look next (links to references/ and examples/) / verification status.
- Paths inside a skill are relative to that skill's directory. Never depend on another skill's files;
  you may *mention* another skill by name (e.g. "see the glsl-shaders skill").
- Be honest about verification: a "Verification status" section lists what was rendered/tested headlessly
  in this repo and what is reference-only (untested).

## Examples
- Deterministic: seed every random source (`randomSeed`/`noiseSeed`, `np.random.default_rng(seed)`), animate
  from frame count not wall-clock time.
- Each runnable example is rendered by `scripts/verify.sh <outdir>`; outputs go to `gallery/<skill>/`.
  `verify.sh` exits non-zero if any example fails or renders a blank image (grayscale stddev < 3).
- Keep examples short (< 150 lines) and self-contained.

## Sources
- `references/sources.md` lists the URLs actually read, with one line on what each supports.
  Do not cite URLs you did not open.

## Coverage and the learning log
- When you add or upgrade a skill, update its row in `docs/coverage.md` (verified / partial / reference / gap).
  Take new work from the `## Gap queue` at the bottom first.
- Add one entry to `docs/learning-log.md` (newest first) with what was added, the sources actually opened
  and how it was checked, or "untested" with the reason.
