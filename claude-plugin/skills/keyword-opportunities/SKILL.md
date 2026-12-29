---
name: keyword-opportunities
description: ASO skill for app store keyword opportunities, from ASOScan, the complete App Store Optimization platform for the App Store and Google Play. When the user wants the best untapped keywords for an app tracked in ASOScan (gap-scored suggestions ranked by opportunity score, each showing which competitors already rank for the term). Also use when the user mentions "what keywords should I target", "find keyword opportunities", "what am I missing", "keyword gaps vs my competitors", or "suggest keywords to add". Can also start tracking the chosen terms. For validating a specific term's volume/difficulty, see keyword-intelligence.
metadata:
  version: 1.4.3
---

# Keyword Opportunities

Answer "what should I target next?" with ASOScan's pre-computed, opportunity-scored
suggestions, then track the winners, all from real numbers.

## When to use

- "What keywords should I add / target?"
- "Where are my keyword gaps vs competitors?"
- "Suggest high-opportunity keywords for my app."

## Getting the data

Pick the first mode that applies, then follow the steps below.

1. **ASOScan tools are connected** (the ASOScan plugin or connector in ChatGPT or Claude, or any MCP client): use the tool named in the table. Tool results have the fields shown below, and a list comes back inside `items`. If a tool answers with a message instead of data (reconnect, credits used up, plan limit, "preparing"), pass that message on and stop.
2. **Not connected**: hand off to **asoscan-setup**. It explains how to sign in to ASOScan.

ASOScan only sees the apps in the user's own account and the competitors they track. Reads are free; the table below gives the cost of every call that is not (failed calls are always free). Before a call that costs more than 2 API credits, or one that uses AI, tell the user the cost and wait for a yes. Before any call that changes data, ask first. Use the `id` that `list_my_apps` (or `get_competitors`) returns as `appId`, never an app name or a store id. Use a country the user tracks the app in (the one they gave when adding it, or the country of its tracked keywords): a free trial tracks up to 3 countries per app, so if a tool says a country is not tracked or the trial or plan ended, tell the user once and do not try other countries.

| Step | Tool | API credits |
|---|---|---|
| Find the app | `list_my_apps` | free |
| Opportunities | `find_keyword_opportunities` | 2 |
| Validate a finalist | `research_keyword` | 8, say the cost first |
| Track the picks (changes data) | `track_keywords` | 2, ask first |

## Steps

1. **Find the app** — `list_my_apps` → use the `id`.
2. **Opportunities** — `find_keyword_opportunities` (**2 credits**,
   limit 1–200). Each row: `{ term, volume, difficulty, opportunityScore,
   competitorRanks[]{ name, rank, isYou } }`. There is **no** "source" field — rank
   by `opportunityScore` and read `competitorRanks` for context (the entry with
   `isYou: true` is the owner; `rank: null` there = you don't rank yet).
3. **(Optional) validate a shortlisted term** — the research call in
   **keyword-intelligence** (8 credits), for a few finalists only.
4. **(Optional) track the picks** — `track_keywords` with
   `{ "terms": [...], "country": "US" }` (**2 credits**, needs a **write** key; up
   to 500 terms) → `{ added[], skipped[]{ term, reason } }`.

## How to prioritize

Sort by `opportunityScore`, then sanity-check each candidate:

1. **Relevant?** Would a searcher for this term actually want this app? Drop
   off-topic high-volume terms — irrelevant downloads churn.
2. **Winnable?** Is `difficulty` realistic for this app's authority?
3. **A real gap?** In `competitorRanks`, `isYou` has a null/poor rank while rivals
   rank well → the sharpest opportunity.

Group into **Quick wins** (high score, low difficulty, relevant, you don't rank)
and **Watchlist** (promising but harder / needs validation).

## Output template

```
### Keyword opportunities — {App} ({country})   ·  credits left: {remaining}

**Quick wins** (track these)
| Keyword | Popularity (0-100) | Difficulty | Score | You rank? | Rivals ranking |
|---|---|---|---|---|---|
| … | … | … | … | no | Rival A #4, Rival B #9 |

**Watchlist**
| Keyword | Popularity (0-100) | Difficulty | Score | Note |
|---|---|---|---|---|

**Next in ASOScan:** track the quick wins → track_keywords,
then place them with `metadata-audit`.
```

If the user approves tracking, call the write endpoint and report `added`/`skipped`.

## Errors, credits & honesty

- If a tool answers with a message instead of data (sign in again, credits used up, plan limit), pass that message on and stop.
- Present numbers cleanly; never track terms without asking; don't overpromise ranks.

## Related

- **keyword-intelligence** — validate a shortlisted term.
- **competitor-analysis** — see which competitors drive the gap.
- **metadata-audit** — place the chosen keywords into the listing.
