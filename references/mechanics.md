# Mechanics reference (light math)

For estimates, not exact calculation. PoB/Savecraft `build_planner` is the
calculator of record; the player's in-game values win.

## Damage

- Base damage (gem level, added damage) multiplies everything after it.
  +levels to the main skill is usually the biggest single lever.
- "Increased" adds together in one bucket: +300% to +320% is ~5% more, not 20%.
- "More" multiplies separately: 20% more is 20% more.
- Enemy resistance reduction / penetration applies after buckets; curses and
  Withered live here.
- DoT does not crit or leech unless a mechanic says so. Crit and leech are dead
  for a pure DoT build.
- Duration does not raise DoT DPS; value it as QoL/safety unless uptime fails.

## Defence

- Cap is 75% unless raised; convert planner values to the current act penalty.
  Overcap only helps as swap room or vs resistance-lowering effects.
- Order: pool (life/ES) → mitigation → recovery. Big pool no recovery dies
  slowly; recovery no pool dies instantly.
- Spirit is a budget; unreserved Spirit above ~30 is usually a missed reservation.
- Movement speed is defence and clear speed; losing 20%+ on boots hurts more
  than most stat gains help.

## Verdict bands

Clear upgrade / sidegrade / downgrade / breaks something. Show the arithmetic
in one or two lines, name uncertainty, label close calls close. Check hard
constraints (requirements, caps, spirit, sockets, weapon type) before damage,
and name what a candidate breaks explicitly.
