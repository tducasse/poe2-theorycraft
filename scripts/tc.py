#!/usr/bin/env python3
"""Tiny deterministic helper for the PoE2 theorycraft skill. Never advises.

  init   create <root>/<slug>/contract.json
  check  list missing contract fields + compact summary
  item   parse pasted item text, tag mods against contract, diff vs equipped

Root: $POE2_ROOT, else ~/poe2-characters. Stdlib only, Python 3.10+.
"""
import argparse, json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("POE2_ROOT", Path.home() / "poe2-characters"))
REQUIRED = ["fantasy", "scaling_axes", "dead_mod_patterns", "defence", "rails"]

# category -> regex over one modifier line; first number is the magnitude.
# This is the shared vocabulary between contract scaling_axes and item tags.
MOD_CATEGORIES = {
    "skill_levels": r"level of all .*skills|to level of .*gem",
    "chaos_damage": r"chaos damage|damage over time multiplier.*chaos|chaos.*damage over time",
    "spell_damage": r"spell damage",
    "damage_over_time": r"damage over time",
    "duration": r"skill effect duration|duration of .*ailments|debuff.*duration",
    "cast_speed": r"cast speed",
    "movement_speed": r"movement speed",
    "energy_shield": r"energy shield",
    "life": r"maximum life|life regeneration|life leech|life on kill",
    "mana": r"maximum mana|mana regeneration|mana leech",
    "spirit": r"to spirit|increased spirit",
    "fire_res": r"fire resistance",
    "cold_res": r"cold resistance",
    "lightning_res": r"lightning resistance",
    "chaos_res": r"chaos resistance",
    "all_res": r"all elemental resistances|all resistances",
    "attributes": r"to (strength|dexterity|intelligence)|to all attributes",
    "crit": r"critical",
    "physical": r"physical damage|adds .*physical",
    "attack": r"attack speed|damage with attacks|attack damage|accuracy",
    "armour": r"armour",
    "evasion": r"evasion",
    "minion": r"minion",
    "elemental_damage": r"(fire|cold|lightning|elemental) damage",
    "ailment": r"chance to (ignite|freeze|shock|poison|bleed)|ailment",
    "wither": r"wither",
    "curse": r"curse",
    "rarity": r"rarity of items",
    "stun": r"stun",
}
RES = {"fire_res": "FireResist", "cold_res": "ColdResist",
       "lightning_res": "LightningResist", "chaos_res": "ChaosResist"}
META_PREFIXES = ("Item Class:", "Rarity:", "Item Level:", "Level:", "Requires:",
                 "Sockets:", "Quality:", "Energy Shield:", "Armour:",
                 "Evasion Rating:", "Spirit:", "Physical Damage:",
                 "Elemental Damage:", "Critical Hit Chance:", "Attacks per Second:",
                 "Weapon Range:", "Block Chance:", "Charm Slots:", "Stack Size:",
                 "Note:", "Unique ID:", "LevelReq:", "Rune:", "Implicits:")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def clean_mods(mods):
    """Drop bookkeeping lines/tags/ranges; ranges become midpoints."""
    out = []
    for mod in mods:
        if not isinstance(mod, str):
            continue
        if re.match(r"(Crafted|Prefix|Suffix|Implicit|Rune|Enchant):", mod):
            continue
        mod = re.sub(r"\{[^}]*\}", "", mod).strip()
        mod = re.sub(r"\(implicit|crafted|rune|enchant\)$", "", mod).strip()
        def mid(m):
            v = (float(m.group(1)) + float(m.group(2))) / 2
            return str(int(v) if v == int(v) else v)
        mod = re.sub(r"\((\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\)", mid, mod)
        if mod:
            out.append(mod)
    return out


def tag_mods(mods):
    totals, per_mod = {}, []
    for mod in clean_mods(mods):
        cats = [c for c, pat in MOD_CATEGORIES.items() if re.search(pat, mod, re.I)]
        if "%" in mod:
            cats = [c + "_pct" if c in ("energy_shield", "life", "mana", "spirit") else c
                    for c in cats]
        m = re.search(r"[+-]?\d+(?:\.\d+)?", mod)
        mag = float(m.group()) if m else None
        if mag is not None and mag == int(mag):
            mag = int(mag)
        per_mod.append({"mod": mod, "cats": cats, "magnitude": mag})
        for c in cats:
            if isinstance(mag, (int, float)):
                totals[c] = totals.get(c, 0) + mag
    if totals.get("all_res"):
        for c in ("fire_res", "cold_res", "lightning_res"):
            totals[c] = totals.get(c, 0) + totals["all_res"]
    return totals, per_mod


def parse_item_text(text):
    lines = [l.strip() for l in text.strip().splitlines()]
    head = [l for l in lines if l and not l.startswith("--------")]
    if not any(l.startswith(META_PREFIXES) for l in lines):
        return {"mods": [l for l in head if l]}
    sections = [s.strip() for s in text.strip().split("--------")]
    first = [l.strip() for l in sections[0].splitlines() if l.strip()]
    item = {"format": "game"}
    for l in first:
        if l.startswith("Item Class:"): item["item_class"] = l.split(":", 1)[1].strip()
        elif l.startswith("Rarity:"): item["rarity"] = l.split(":", 1)[1].strip()
    names = [l for l in first if not l.startswith(("Item Class:", "Rarity:"))]
    if names: item["name"] = names[0]
    if len(names) > 1: item["base"] = names[1]
    mods = []
    for section in sections[1:]:
        for l in section.splitlines():
            l = l.strip()
            if not l or l.startswith(META_PREFIXES):
                if l.startswith("Item Level:"): item["item_level"] = _num(l.split(":", 1)[1])
                continue
            if l.startswith(("Requirements:", "Level ", "Str ", "Dex ", "Int ")) and len(l) < 30:
                continue
            mods.append(l)
    item["mods"] = mods
    return item


def _num(v):
    try:
        f = float(str(v).strip())
        return int(f) if f == int(f) else f
    except ValueError:
        return v


def contract_path(character):
    return ROOT / slugify(character) / "contract.json"


def load_contract(character):
    p = contract_path(character)
    return json.loads(p.read_text()) if p.exists() else None


def cmd_init(a):
    p = contract_path(a.name)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text(json.dumps({
            "name": a.name, "fantasy": a.fantasy or "", "class": "", "ascendancy": "",
            "main_skills": [], "scaling_axes": [], "dead_mod_patterns": [],
            "defence": "", "constraints": {}, "rails": [], "queue": [], "decisions": [],
            "updated": datetime.now(timezone.utc).date().isoformat(),
        }, indent=2))
    print(json.dumps({"ok": True, "contract": str(p)}))


def cmd_check(a):
    c = load_contract(a.character)
    if c is None:
        print(json.dumps({"ok": False, "error": "no contract; run init"})); return
    missing = [f for f in REQUIRED if not c.get(f)]
    print(json.dumps({
        "character": c.get("name"), "ok": not missing, "missing": missing,
        "class": c.get("class"), "ascendancy": c.get("ascendancy"),
        "main_skills": c.get("main_skills", []),
        "scaling_axes": c.get("scaling_axes", []),
        "dead_mod_patterns": c.get("dead_mod_patterns", []),
        "rails": len(c.get("rails", [])), "queue": c.get("queue", []),
        "decisions": len(c.get("decisions", [])),
    }))


def cmd_item(a):
    text = Path(a.item_file).read_text() if a.item_file else sys.stdin.read()
    item = parse_item_text(text)
    c = load_contract(a.character) or {}
    axes = set(c.get("scaling_axes", []))
    dead_patterns = c.get("dead_mod_patterns", [])
    totals, per_mod = tag_mods(item["mods"])
    dead = [m for m in clean_mods(item["mods"])
            if any(re.search(p, m, re.I) for p in dead_patterns)]
    out = {
        "item": {k: item.get(k) for k in ("name", "base", "rarity", "item_class", "item_level")
                 if item.get(k) is not None},
        "dead_mods": dead,
        "useful_categories": sorted(set(totals) & axes),
        "category_totals": totals,
    }
    if a.equipped_file:
        eq_text = Path(a.equipped_file).read_text()
        eq = parse_item_text(eq_text)
        if eq.get("format") != "game":
            eq["mods"] = [l.strip() for l in eq_text.splitlines() if l.strip()]
        eq_totals, _ = tag_mods(eq["mods"])
        cats = set(totals) | set(eq_totals)
        out["delta"] = {k: totals.get(k, 0) - eq_totals.get(k, 0)
                        for k in sorted(cats) if totals.get(k, 0) != eq_totals.get(k, 0)}
        out["res_delta"] = {k: out["delta"].get(k, 0) for k in RES if out["delta"].get(k, 0)}
    if a.slot:
        out["slot"] = a.slot
    out["note"] = ("Flat mod categories only (first number per line); equipped text from "
                   "Savecraft is used as given. Percentage scaling, conditions, unique effects "
                   "and caps are judgement; equipped ranges are not approximated.")
    print(json.dumps(out, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("init"); q.add_argument("--name", required=True)
    q.add_argument("--fantasy"); q.set_defaults(fn=cmd_init)
    q = sub.add_parser("check"); q.add_argument("--character", required=True)
    q.set_defaults(fn=cmd_check)
    q = sub.add_parser("item"); q.add_argument("--character", required=True)
    q.add_argument("--slot"); q.add_argument("--item-file")
    q.add_argument("--equipped-file"); q.set_defaults(fn=cmd_item)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
