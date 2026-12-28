# ASOScan ASO skill plugin for Claude

The ASO skill for Claude, from ASOScan, the complete App Store Optimization platform for the App Store and Google Play. Ask about your own iOS and Android apps in plain words and get your real numbers: ASO score and recommendations, keyword research with volume and difficulty, keyword opportunities, rank tracking, competitor keywords, review insights and review reply drafts.

## What the plugin holds

- Nine ASO skills (`skills/`). The skill `aso-fundamentals` answers general ASO questions without an account.
- The ASOScan connector (`.mcp.json`, `https://asoscan.com/mcp`). The data skills use its tools.

## Install

In Claude Code:

```
/plugin install asoscan --marketplace ASOScan/aso-skills
```

On older Claude Code versions, run `/plugin marketplace add ASOScan/aso-skills`, then `/plugin install asoscan@asoscan`.

## How it connects

The plugin asks for no API key and reads none from your computer. The first time a skill needs your data, Claude asks you to sign in to ASOScan (OAuth). In Claude Code, run `/mcp`, pick **asoscan** and sign in. You need an ASOScan account with your app added; new accounts start with a 7-day free trial. To disconnect, open ASOScan **Settings, Connected AI apps**.

A review reply goes to the store only after you approve the exact text, and only for an app connected to App Store Connect or Google Play Console. ASOScan does not publish listing text to the stores and has no download or revenue data.

## Source

This folder is generated from the [ASOScan/aso-skills](https://github.com/ASOScan/aso-skills) repository. Do not edit `skills/` here: change the skills at the repository root. Privacy policy: <https://asoscan.com/legal/privacy>. Support: support@asoscan.com.
