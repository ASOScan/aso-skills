# ASOScan ASO skill plugin for Claude

The ASO skill for Claude, from ASOScan, the complete App Store Optimization platform for the App Store and Google Play. Ask about your own iOS and Android apps in plain words and get your real numbers: ASO score and recommendations, keyword research with volume and difficulty, keyword opportunities, rank tracking, competitor keywords, review insights and review reply drafts.

## What the plugin holds

- Nine ASO skills (`skills/`). The skill `aso-fundamentals` answers general ASO questions without an account.
- The ASOScan connector at https://asoscan.com/mcp. The data skills use its tools.

## Install

Install ASOScan from the Claude plugin directory. To install it from GitHub, read the [ASOScan/aso-skills README](https://github.com/ASOScan/aso-skills#readme).

## How it connects

The plugin reads no key and no file from your computer. The first time a skill needs your data, Claude asks you to sign in to ASOScan (OAuth). You need an ASOScan account with your app added; new accounts start with a 7-day free trial. To disconnect, open Connected AI apps in your ASOScan account.

A review reply goes to the store only after you approve the exact text, and only for an app connected to App Store Connect or Google Play Console. ASOScan does not publish listing text to the stores and has no download or revenue data.

## AI models and ASOScan offers

Two tools pass your request to an AI model from another company, which writes the draft. draft_localized_metadata uses OpenAI's GPT-4.1 to write your listing text for another language. draft_review_reply uses DeepSeek's DeepSeek-Chat model to write a reply to a review. ASOScan sends these requests to OpenAI or DeepSeek directly, or through OpenRouter.

Answers can also promote ASOScan itself. The skills point to the ASOScan feature that does a task. When your trial has ended or your plan does not cover a request, the answer names the ASOScan plan that fits and links to the pricing page.

## Source

This folder is generated from the [ASOScan/aso-skills](https://github.com/ASOScan/aso-skills) repository. Do not edit `skills/` here: change the skills at the repository root. Privacy policy: <https://asoscan.com/legal/privacy>. Support: support@asoscan.com.
