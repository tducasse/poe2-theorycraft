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

## Rate-limit headers

Every trade2 response carries the live limits (observed format, one policy per endpoint):

```
X-Rate-Limit-Policy: trade-search-request-limit
X-Rate-Limit-Rules: Ip
X-Rate-Limit-Ip: 5:10:60,15:60:300,30:300:1800,300:21600:3600
X-Rate-Limit-Ip-State: 4:10:0,4:60:0,4:300:0,4:21600:0
```

- Each comma-separated window is `limit:window_seconds:penalty_seconds`.
- Each state entry is `used:window_seconds:restricted_seconds`. `restricted_seconds > 0` means that window is already blocked — stop and wait that many seconds before any call to that endpoint.
- Search (`trade-search-request-limit`) and fetch (`trade-fetch-request-limit`) have separate policies and buckets; do not treat one call as using the other's quota.
- Capture headers on every call (`curl -D /tmp/poe2-headers.txt` or equivalent) instead of assuming the sample numbers above still apply. Stay well under the limits (at least one slot of headroom), since other clients on the same IP share the buckets.
- Before retrying after any error, re-read the state headers. On 429, wait the stated restriction/window (or `Retry-After` if present); never busy-retry or loop.

Check the latest response headers before each call:

```bash
python3 - <<'EOF'
import pathlib, re
h = pathlib.Path("/tmp/poe2-headers.txt").read_text()
for k in ("policy", "rules", "ip", "ip-state"):
    m = re.search(rf"^x-rate-limit-{k}:\s*(.+)$", h, re.M | re.I)
    if not m:
        continue
    for entry in m.group(1).strip().split(","):
        parts = entry.split(":")
        if k == "ip-state" and len(parts) == 3 and int(parts[2]) > 0:
            print("BLOCKED for", parts[2], "s (window", parts[1], "s)")
        else:
            print(k, entry.strip())
EOF
```

Use this check before a follow-up call; if it reports `BLOCKED`, stop and wait instead of sending the request.

## Reading price

- `listing.price`: `amount` + `currency` as listed. The API does **not** convert currencies. Quote currencies separately; use Savecraft `economy` for poe.ninja reference values if a conversion is needed.
- `listing.account.online` + `listing.indexed`: timestamp of listing; stale or offline cheap listings are common.
- These are asking prices, not completed sales. Report the low end and typical ask among the top ~5 online listings, mention spread/outliers, and call an exact value a judgement.
- No results: loosen one thing at a time (drop the least important mod or lower its min roll, widen price, switch `online` -> `available`) and say what you loosened. Do not silently widen past the item's actual mods.
- If the shell/HTTP tools are unavailable, say so and fall back to Savecraft `economy` instead of guessing a price.
