url: https://integrationdoctor.com/blog/n8n-stripe-webhook-node-errors

By Ahmed Memon

December 28, 2026

2 min read

# n8n + Stripe Webhook Errors: Common Causes

n8n is a trademark of n8n GmbH — shown to identify the tool, not as an endorsement.

n8n's Webhook node is a general-purpose HTTP receiver — it doesn't know anything about Stripe specifically, which is exactly why Stripe-specific failures (mainly signature verification) need an extra node most tutorials skip.

## Most common: test URL registered instead of production

While a workflow is open in the n8n editor, the Webhook node shows a test URL that only listens while you're actively watching the editor for a test execution. The production URL — a different path — only goes live once the workflow is saved and the Active toggle is switched on. Registering the test URL in Stripe's Dashboard means the workflow appears to work during setup and then stops the moment you close the editor.

## Verifying the Stripe signature inside n8n

The Webhook node doesn't verify signatures itself. You need a Code node right after it that recomputes the HMAC — and this only works correctly if you've enabled "Raw Body" in the Webhook node's options, since by default n8n parses the incoming body as JSON before your Code node ever sees it, which breaks the signature check the same way it does in any other framework:

// Code node, after Webhook node with "Raw Body" enabled const crypto = require('crypto'); const sigHeader = $input.item.json.headers['stripe-signature']; const rawBody = $input.item.json.body; // the raw string, not the parsed object // parse sigHeader's t= and v1= components, recompute HMAC-SHA256 // against `${t}.${rawBody}` using your webhook secret, compare to v1

## If the workflow triggers but fails partway through

Check whether a downstream node — commonly an HTTP Request node calling an external API — is erroring, and whether the workflow has an error workflow configured under its settings. Without one, a failure mid-workflow after the webhook has already been acknowledged leaves your system in a half-updated state with no alert raised anywhere, which is a separate problem from the webhook not firing at all and needs its own fix (an error-handling branch, not a webhook configuration change).

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Why does my n8n workflow never trigger when Stripe sends an event?

The single most common cause is pointing Stripe's webhook endpoint at the Webhook node's test URL (shown while the workflow is open in the editor) instead of its production URL, which only becomes active once the workflow is saved and activated. Test and production URLs are different paths on self-hosted n8n and on n8n Cloud — confirm which one is registered in the Stripe Dashboard.

### Can I verify the Stripe signature inside n8n itself?

n8n's Webhook node doesn't verify Stripe signatures natively. You need a Code node immediately after the Webhook node that recomputes the HMAC using the raw body and your webhook secret — and that only works if the Webhook node's 'Raw Body' option is enabled, since by default n8n parses the incoming JSON before your Code node ever sees it.

### Why does the workflow trigger but then fail partway through?

Check whether a downstream node (commonly an HTTP Request node calling an external API) is failing and whether the workflow's error-workflow setting is configured — without one, a mid-workflow failure can leave your system in a half-updated state with no alert, which is a separate problem from the webhook not firing at all.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### n8n Webhook Node Timeout or 404: The Fix

Why an n8n production webhook URL 404s or times out, and the real difference between test and production webhook URLs.
