# Integration Plan

The MVP records a source channel and supports URLs. It does not yet connect to external platforms.

## Telegram
Future adapter using the official Bot API. Bot tokens belong in deployment secrets, never GitHub.

## WhatsApp
Future adapter using WhatsApp Business Platform / Cloud API. Requires eligible business setup, approved number, webhook verification and access tokens. Do not automate personal WhatsApp through unofficial tools.

## Google Drive
Future adapter using Drive API with OAuth or a narrowly scoped service account. Index only approved folders and preserve permission-aware links.

## Website
Future authenticated API client and upload/search interface.

## Before enabling connectors
Confirm administrator permission, official API terms, allowed data, access rules, secrets storage, sample-data tests, rate limits and deletion behaviour.
