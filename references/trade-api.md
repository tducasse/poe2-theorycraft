# Live price checks — Path of Exile Trade2 API

Tested 2026-12-30 against `https://www.pathofexile.com/api/trade2/` on Standard and Conquerors of Wraeclast. Read-only, no login. Calls are rate-limited per IP: keep it to one search + one fetch per price check.

## Endpoints

| Method | Path | Use |
|---|---|---|
| GET | `/api/trade2/data/leagues` | pick the exact league id |
| GET | `/api/trade2/data/stats` | resolve modifier text to a stat id (large, ~1 MB) |
| GET | `/api/trade2/data/items` | item bases and categories |
| GET | `/api/trade2/data/filters` | valid filter groups and options |
| POST | `/api/trade2/search/{league}` | returns listing ids + total |
| GET | `/api/trade2/fetch/{ids}?query={searchId}` | listing details for up to 10 ids |

League ids are not guessed: read `/data/leagues` and URL-encode the exact id (`Conquerors%20of%20Wraeclast`). Send a descriptive User-Agent. Never invent stat ids; resolve them live.

## Search

JSON body shape:

```json
{
  "query": {
    "status": { "option": "online" },
    "name": "Hinekora's Sight",
    "type": "Stellar Amulet",
    "stats": [
      { "type": "and", "filters": [
        { "id": "explicit.stat_2250533757", "value": { "min": 25 } }
      ] }
    ],
    "filters": {
      "type_filters": { "filters": { "rarity": { "option": "rare" }, "category": { "option": "armour.boots" } } },
      "trade_filters": { "filters": { "price": { "option": "exalted", "max": 5 } } }
    }
  },
  "sort": { "price": "asc" }
}
```

Tested rules:

- `stats` sits at `query.stats`, **not** inside `query.filters`.
- Omit `stats` entirely when there are none; `"stats":[{"type":"and","filters":[]}]` returns 400 Invalid query.
- `name` + `type` for a unique (name alone works; wrong base gives 0 results). No need for rarity filter.
- Rare: `type_filters.rarity = rare`, a `category` (e.g. `armour.boots`) or exact base `type`, plus 2–3 decisive mods in `stats`. `stats[].value` uses `min` / `max`.
- `status.option`: `online` (online seller), `available` (instant buyout), `any`.
- `trade_filters.price.option` is a currency (`exalted`, `divine`, `chaos`, …) with `min`/`max`.
- `misc_filters.filters.corrupted.option` (`true`/`false`), `type_filters.filters.ilvl` (`min`/`max`) are available if they change the price.

Search response: `{ "id": "<searchId>", "result": ["<listingId>", ...], "total": N }`.

## Resolving a stat id from item text

```bash
curl -sS -A "poe2-theorycraft-skill/1.0" \
  https://www.pathofexile.com/api/trade2/data/stats -o /tmp/poe2-stats.json

python3 - <<'EOF'
import json
want = "#% increased movement speed"  # lowercase, keep # placeholders
for g in json.load(open("/tmp/poe2-stats.json"))["result"]:
    for e in g.get("entries", []):
        if e["text"].lower() == want:
            print(e["id"], "|", e["text"])
EOF
```

- Item text uses `#` for rolls (e.g. `#% increased Movement Speed`). Match the exact text, not a substring.
- `explicit.stat_*` for explicit mods, `implicit.stat_*` for implicits, `pseudo.*` for aggregate pools (e.g. total resistance/life) when broad matching is wanted.
- If checking an item already fetched from trade2, each mod carries `hash` (`stat.explicit.stat_...`); drop the `stat.` prefix to get the filter id.

## Tested commands

Unique, cheapest first:

```bash
curl -sS -A "poe2-theorycraft-skill/1.0" \
  -H "Content-Type: application/json" \
  -X POST "https://www.pathofexile.com/api/trade2/search/Standard" \
  -d '{"query":{"status":{"option":"online"},"name":"Hinekora'"'"'s Sight","type":"Stellar Amulet"},"sort":{"price":"asc"}}'
```

Rare boots, 25%+ movement speed, <= 5 exalted:

```bash
cat > /tmp/poe2-q.json <<'EOF'
{"query":{"status":{"option":"online"},"stats":[{"type":"and","filters":[{"id":"explicit.stat_2250533757","value":{"min":25}}]}],"filters":{"type_filters":{"filters":{"rarity":{"option":"rare"},"category":{"option":"armour.boots"}}},"trade_filters":{"filters":{"price":{"option":"exalted","max":5}}}}},"sort":{"price":"asc"}}
EOF
curl -sS -A "poe2-theorycraft-skill/1.0" \
  -H "Content-Type: application/json" \
  -X POST "https://www.pathofexile.com/api/trade2/search/Standard" \
  -d @/tmp/poe2-q.json -o /tmp/poe2-search.json
```

Fetch the top results:

```bash
python3 - <<'EOF' > /tmp/poe2-fetch.env
import json
d = json.load(open("/tmp/poe2-search.json"))
print("IDS=" + ",".join(d["result"][:10]))
print("SID=" + d["id"])
EOF
. /tmp/poe2-fetch.env
curl -sS -A "poe2-theorycraft-skill/1.0" \
  -G "https://www.pathofexile.com/api/trade2/fetch/$IDS" \
  --data-urlencode "query=$SID" -o /tmp/poe2-fetch.json
```

Read the listings (summary only; never paste raw JSON to the player):

```bash
python3 - <<'EOF'
import json
for r in json.load(open("/tmp/poe2-fetch.json"))["result"]:
    l, it = r["listing"], r["item"]
    price = l.get("price") or {}
    print(price.get("amount"), price.get("currency"),
          "| online:", bool(l.get("account", {}).get("online")),
          "|", it.get("name") or it.get("typeLine"),
          "|", [m["description"] for m in it.get("explicitMods", [])])
EOF
```

Fetch works without `query`, but pass the search id. Fetch rate limit is tighter than search (observed policy: 12 ids / 4 s); one fetch per search is plenty.

## Staying under the rate limit

Prefer never hitting 429 over recovering from it. These rules are enough for normal use:

- **Default budget: one search + one fetch per price check.** Do not run trial/pilot searches, do not fire parallel requests, and do not re-run a search to "see if more show up". Build the query completely (filters and stat ids validated locally against `/data/filters` and `/data/stats`) before sending it — an invalid 400 still costs a request slot.
- **Cache immutable data.** Fetch `/data/leagues` and `/data/stats` at most once per session (or reuse `/tmp/poe2-stats.json` if already present); never re-download stats per item. Reuse a recommendation from earlier in the same session unless the player asks for a fresh check.
- **Batch fetches.** `fetch` takes up to 10 ids at once; request the top 5–10 in a single call instead of fetching one at a time.
- **One attempt, not a loop.** If a request fails (network, 400, 429), do not retry automatically or try variants in a loop. Report the failure (or fall back to `economy`) and stop. Rate limiting is per IP and shared with other clients/browsers on the machine, so leave headroom rather than using the last slot.
- **Wait between price checks.** Before a second trade2 call in the same session, check the response headers below; if any window has no spare slot, wait the remaining window (search windows are as short as 10 s) instead of sending.

Every successful trade2 response carries the counters (observed format, one policy per endpoint):

```
X-Rate-Limit-Policy: trade-search-request-limit
X-Rate-Limit-Rules: Ip
X-Rate-Limit-Ip: 5:10:60,15:60:300,30:300:1800,300:21600:3600
X-Rate-Limit-Ip-State: 4:10:0,4:60:0,4:300:0,4:21600:0
```

- Each limit entry is `limit:window_seconds:penalty_seconds`; the matching state entry is `used:window_seconds:restricted_seconds`.
- Search (`trade-search-request-limit`) and fetch (`trade-fetch-request-limit`) have separate policies and buckets; one call does not consume the other's quota.
- Always capture headers (`curl -D /tmp/poe2-headers.txt` or equivalent); do not rely on the sample numbers above. If `restricted_seconds > 0`, stop for that long. If `used` is at or near `limit`, wait out that window first.
- After a 429, wait the stated restriction/window (or `Retry-After` if present) and do not retry automatically — only after the player asks again.

Check headers before any follow-up call:

```bash
python3 - <<'EOF'
import pathlib, re
h = pathlib.Path("/tmp/poe2-headers.txt").read_text()
def field(k):
    m = re.search(rf"^x-rate-limit-{k}:\s*(.+)$", h, re.M | re.I)
    return [e.strip() for e in m.group(1).split(",")] if m else []
limits = {int(w): int(l) for l, w, _ in (e.split(":") for e in field("ip"))}
for e in field("ip-state"):
    used, w, restricted = map(int, e.split(":"))
    lim = limits.get(w, 0)
    if restricted:
        print(f"BLOCKED {restricted}s ({w}s window)")
    else:
        print(f"{w}s window: {used}/{lim} used, {lim - used} left")
EOF
```

If the output shows `BLOCKED` or `0 left` (or only one slot left in a tight window), wait before sending the next request instead of spending the last slot.

## Reading price

- `listing.price`: `amount` + `currency` as listed. The API does **not** convert currencies. Quote currencies separately; use Savecraft `economy` for poe.ninja reference values if a conversion is needed.
- `listing.account.online` + `listing.indexed`: timestamp of listing; stale or offline cheap listings are common.
- These are asking prices, not completed sales. Report the low end and typical ask among the top ~5 online listings, mention spread/outliers, and call an exact value a judgement.
- No results: loosen one thing at a time (drop the least important mod or lower its min roll, widen price, switch `online` -> `available`) and say what you loosened. Do not silently widen past the item's actual mods.
- If the shell/HTTP tools are unavailable, say so and fall back to Savecraft `economy` instead of guessing a price.
