---
name: keyword-spy
description: ASO skill for competitor keyword spy, from ASOScan, the complete App Store Optimization platform for the App Store and Google Play. When the user wants to reverse-look-up every keyword an app ranks for using ASOScan's keyword-spy (the full set of terms an app appears under, community rank pool plus discovered terms), flagged by whether you already track them. Also use when the user mentions "what keywords does this app rank for", "reverse keyword lookup", "spy on a competitor's keywords", "what search terms is X winning", or "which of their keywords am I missing". For the fuller competitive picture, see competitor-analysis.
metadata:
  version: 1.4.6
---

# Keyword Spy

See the full keyword footprint of an app — yours or a tracked competitor's — with
ASOScan, and mine it for real terms you should be targeting too.

## When to use

- "What keywords does `<app>` rank for?"
- "Spy on `<competitor>`'s keywords."
- "Which of their terms am I not tracking?"

## Getting the data

Pick the first mode that applies, then follow the steps below.

1. **ASOScan tools are connected** (the ASOScan plugin or connector in ChatGPT or Claude, or any MCP client): use the tool named in the table. Tool results have the fields shown below, and a list comes back inside `items`. If a tool answers with a message instead of data (reconnect, credits used up, plan limit, "preparing"), pass that message on and stop.
2. **Not connected**: hand off to **asoscan-setup**. It explains how to sign in to ASOScan.

ASOScan only sees the apps in the user's own account and the competitors they track. Reads are free; the table below gives the cost of every call that is not (failed calls are always free). Before a call that costs more than 2 API credits, or one that uses AI, tell the user the cost and wait for a yes. Before any call that changes data, ask first. Use the `id` that `list_my_apps` (or `get_competitors`) returns as `appId`, never an app name or a store id. Use a country the user tracks the app in (the one they gave when adding it, or the country of its tracked keywords): a free trial tracks up to 3 countries per app, so if a tool says a country is not tracked or the trial or plan ended, tell the user once and do not try other countries.

| Step | Tool | API credits |
|---|---|---|
| Find the app | `list_my_apps` | free |
| Is the rival tracked? | `get_competitors` | free |
| Add the rival by store link (changes data) | `add_competitor` | 2, ask first |
| Spy | `spy_competitor_keywords` | 2 |

## Steps

1. **Find the app** — `list_my_apps` → use the `id`.
   - **Own app** → spy it directly.
   - **A rival** → it must be a **tracked competitor** first. Check
     `get_competitors`; if absent, add it via
     `add_competitor` (2 credits),
     then spy the returned competitor's `id`. Add-by-URL only — there's no lookup
     by app name.
2. **Spy** — `spy_competitor_keywords` (**2 credits**) →
   `{ appName, totalKeywordsFound, communityPoolSize, discoveryStatus,
   keywords[]{ term, rank, volume, difficulty, origin, isTracked } }`.
   - `origin` = `"community"` or `"discovered"`; `isTracked` = already in your set.
   - `discoveryStatus` = `"cached"` or `"none"`. The public API doesn't trigger a
     fresh crawl, so a just-added competitor may be sparse until ASOScan's
     background discovery has cached results — re-calling won't add more right away.

## How to analyze

1. **Coverage** — how many terms, split by `origin`.
2. **Steal list** (the payoff) — terms the *competitor* ranks for that are relevant
   to your app AND `isTracked = false`. Filter for relevance first.
3. **Overlap** — terms you both rank for (battlegrounds).
4. Feed the best into **keyword-intelligence** (validate) then **keyword-opportunities**
   (track) — the natural next steps in ASOScan.

## Output template

```
### Keyword spy — {target app} ({country})   ·  credits left: {remaining}

Ranks for **{totalKeywordsFound}** keywords ({communityPoolSize} pooled · rest discovered).

**Terms worth stealing** (they rank, relevant, not yours yet)
| Keyword | Rank | Origin | Note |
|---|---|---|---|

**Shared battlegrounds**
| Keyword | Their rank | Origin |
|---|---|---|
```

## Errors, credits & honesty

- If a tool answers with a message instead of data (sign in again, credits used up, plan limit), pass that message on and stop.
- A term appearing in spy is a ranking signal, not proof it suits your app — filter
  for relevance. Clean numbers only.

## Related

- **competitor-analysis** — the fuller competitive picture.
- **keyword-intelligence** — validate stolen terms.
- **keyword-opportunities** — track the winners.
