# poe2-theorycraft

Minimal Muse skill: plan and babysit Path of Exile 2 characters against the
player's own build contract, with live character data from the Savecraft MCP
connector.

## Install on Muse

Put this folder at `~/workspace/custom-skills/poe2-theorycraft` (so
`skill.yaml` and `SKILL.md` sit at that root), then start a new conversation.
Character contracts live at `~/poe2-characters/<slug>/contract.json`.

## Helper

```sh
python3 scripts/tc.py init --name Kalimayrelle --fantasy "..."
python3 scripts/tc.py check --character Kalimayrelle
python3 scripts/tc.py item --character Kalimayrelle --slot Boots \
  --item-file item.txt --equipped-file equipped-mods.txt
```

Stdlib only, Python 3.10+. Tests: `python3 -m unittest discover -s tests`.

No game data lives in this repo. Savecraft provides character state,
passive-tree lookups, prices and build-planner stats; `SKILL.md` carries the
judgement.
