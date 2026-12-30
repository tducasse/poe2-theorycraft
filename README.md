# poe2-theorycraft

Plan and babysit Path of Exile 2 characters against the player's own plan,
with live character data from the Savecraft MCP connector. Pure text: no
scripts, no runtime, no game data in the repo.

Works with any agent that can read an Agent Skill (`SKILL.md`) and has the
Savecraft connector; if the connector is absent, it asks the player for the
character data instead.

## Install

- **Muse:** put this folder at `~/workspace/custom-skills/poe2-theorycraft`.
  `skill.yaml` is the Muse manifest; other agents ignore it.
- **Claude Code / other Agent Skills clients:** put the folder in your skills
  directory (`SKILL.md` carries name + description).
- **Anything else:** give the agent `SKILL.md` plus `references/` and
  `templates/`.

Each character's plan is a Markdown file at `~/poe2/<name>.md`.

## Use

- `plan a new character: I want ...`
- `check my <character>`
- `is this item good for <character>? <paste item text>`
- `what is this worth? <paste item text>`
- `next notable for <character>?`
