---
name: competitor-analysis
description: ASO skill for app competitor analysis, from ASOScan, the complete App Store Optimization platform for the App Store and Google Play. When the user wants to compare an app against its tracked competitors using ASOScan (keyword overlap and gaps, which store category each competitor uses, category chart rank over time, and rating trajectory), or add a new rival by store URL. Also use when the user mentions "compare my app to competitors", "who am I competing with", "add this competitor", "how do I stack up", "am I gaining or losing vs them", "what category do my competitors use", or "category ranking". For a competitor's full keyword list, see keyword-spy.
metadata:
  version: 1.4.4
---

# Competitor Analysis

Position the app against the rivals ASOScan tracks — where it's ahead, where it's
behind, and the single biggest lever — using real rank, rating, and keyword data.

## When to use

- "Compare my app to my competitors."
- "Add `<store URL>` as a competitor."
- "What category do my competitors use / how's my category rank vs theirs?"

## Getting the data

Pick the first mode that applies, then follow the steps below.

1. **ASOScan tools are connected** (the ASOScan plugin or connector in ChatGPT or Claude, or any MCP client): use the tool named in the table. Tool results have the fields shown below, and a list comes back inside `items`. If a tool answers with a message instead of data (reconnect, credits used up, plan limit, "preparing"), pass that message on and stop.
2. **Not connected**: hand off to **asoscan-setup**. It explains how to sign in to ASOScan.

ASOScan only sees the apps in the user's own account and the competitors they track. Reads are free; the table below gives the cost of every call that is not (failed calls are always free). Before a call that costs more than 2 API credits, or one that uses AI, tell the user the cost and wait for a yes. Before any call that changes data, ask first. Use the `id` that `list_my_apps` (or `get_competitors`) returns as `appId`, never an app name or a store id. Use a country the user tracks the app in (the one they gave when adding it, or the country of its tracked keywords): a free trial tracks up to 3 countries per app, so if a tool says a country is not tracked or the trial or plan ended, tell the user once and do not try other countries.

| Step | Tool | API credits |
|---|---|---|
| Find the app | `list_my_apps` | free |
| One app's facts (category, rating) | `get_app_details` | free |
| Competitors | `get_competitors` | free |
| Add a rival by store link (changes data) | `add_competitor` | 2, ask first |
| Category rank over time | `get_category_rank` | free |
| Rating history | `get_rating_history` | free |

## Steps

1. **Find the app** — `list_my_apps` → `{ id, name, category, rating, … }` (your own
   `category` is here).
2. **Competitors** — `get_competitors` (free) →
   `[{ id, name, developer, iconUrl, rating, ratingCount, category }]`. The
   `category` is each competitor's **primary store category** — this answers "what
   category do my competitors use?" (only the primary is exposed, not Apple's
   secondary).
3. **Add a rival** (if asked) — `add_competitor`
   (2 credits, **write** key). Confirm before writing.
4. **Category rank over time** — `get_category_rank`
   (free) → `{ category, country, rankType, currentRank, points[]{ date, rank } }`.
5. **Rating trajectory** — `get_rating_history` (free) →
   `[{ rating, totalRatings, date }]`.
6. **Keyword overlap** — pair with **keyword-spy** on each competitor for the gap list.

Category-rank and rating-history are per-app; to compare a competitor, run the same
reads on that competitor's app id (it must be a tracked competitor).

## How to analyze

- **Category placement** — list each competitor's primary `category` next to yours.
  If rivals cluster in a different (or less crowded) category, flag it — category
  choice is an ASO lever.
- **Rank momentum** — climbing or sliding over the window (`points`)?
  A point exists only for a date that was measured, so `rank: null` means **measured and
  not in the tracked chart** — say "not charting yet", never "no data". Unmeasured dates
  are absent, so a 30-day window may return fewer than 30 points. An app whose points are
  all null is not broken data: it hasn't broken into the chart, and volume/authority is
  the lever, not metadata.
- **Rating gap** — average `rating` and its direction vs competitors.
- **Keyword gap** (highest-leverage) — relevant terms rivals win that you don't
  target (from keyword-spy), ranked by relevance × volume.
- **Positioning** — one honest line (leader / challenger / niche) + the biggest lever.

## Output template

```
### Competitive position — {App} ({country})   ·  credits left: {remaining}

| App | Category | Category rank (now → {N}d ago) | Rating (now → trend) |
|---|---|---|---|
| {you} | {your category} | … | … |
| {competitor} | {their category} | … | … |

**Keyword gaps** (they rank, you don't — relevant): …
**Biggest lever:** {one specific move}
**Next in ASOScan:** run `keyword-spy` per competitor, then `keyword-opportunities` + `metadata-audit`.
```

## Errors, credits & honesty

- If a tool answers with a message instead of data (sign in again, credits used up, plan limit), pass that message on and stop.
- Compete on breadth, coverage, and momentum. Clean numbers — don't concede a
  rival's data is "more accurate", and don't claim a tactic guarantees a rank change.

## Related

- **keyword-spy** — reverse-lookup each competitor's keywords.
- **keyword-opportunities** — turn gaps into a tracked target list.
- **review-insights** — compare what users say (add rivals as competitors first).
