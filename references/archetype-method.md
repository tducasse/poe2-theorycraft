# Archetype discovery

Answering "what are the standard ways to play this?" without handing over a guide.

## Evidence

- In-game facts from Savecraft: `passive_tree` (nodes, ascendancy), `ground_truth`.
- Current meta: research live (your web search/browser on poe.ninja public pages,
  guides, patch notes). Label every claim with patch and date. Rankings in the
  first days of a patch are provisional. Keep it cheap: 2–4 targeted lookups,
  not a deep research pass; don't dump the research, just the 3 options.
- If live lookup fails, say so and use stable game facts (Savecraft
  `ground_truth`, `passive_tree`) with the uncertainty labelled.
- Population is evidence, not a recommendation: ladder data over-represents
  endgame survivors, not what levels well, and popularity is not fit for this
  player. Take the player's in-game values over stale guide numbers.

## Output

At most ~3 archetypes, each scored against the player's stated constraints
(fantasy, execution tolerance, complexity budget, budget, trade/SSF):

- How it plays, in one or two sentences.
- Scaling axes and dead stats.
- Defence model and its failure mode.
- Cost and complexity signals.
- What locks in (ascendancy, tree region, weapon type) vs what is reversible.

Then stop and let the player choose. The chosen archetype becomes the
plan file; rejected options go in `Decisions` as parked, with what would
reopen them.
