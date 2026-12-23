url: https://integrationdoctor.com/blog/base44-stripe-webhook-401-error

By Ahmed Memon

December 17, 2026

2 min read

# Base44 Stripe Webhook 401 Error: The Real Fix

Base44 is honest about this one. It's listed, by name, in their own API-page documentation under webhook troubleshooting: "My Stripe webhook gets a 401 error." That's unusual for a vendor to admit in writing. It also means the fix isn't a guess — it's theirs.

## What Base44's own docs say to check, in order

First, verify the Stripe-Signature header against the raw request body using your STRIPE_WEBHOOK_SECRET, and reject the request outright if it doesn't match. Second, check that the registered webhook URL uses the function's exact name. Third — and this is the one people skip — publish your app so the latest version of that function is actually live.

## Why the "publish" step is usually the real cause

Base44 versions functions by publish, not by save. You can edit a webhook handler, test it, feel done, and still have Stripe calling an unpublished, older draft. That older version can be checking against a stale secret, or missing a fix you already made. The 401 looks like a signature problem. It's actually a deploy problem wearing a signature problem's symptoms.

// what Stripe sees vs. what you think is live Stripe dashboard webhook URL: https://app.base44.com/api/apps/{appId}/functions/stripeWebhook Your editor: "I fixed the signature check." Reality: that fix is in the draft. The published function is still the old one. Fix: Publish the app. Then re-send a test event from Stripe's dashboard.

## The sandbox vs. live endpoint trap

Base44 exposes two different endpoints — one for sandbox Stripe events, one for live events — and each checks against a different webhook secret. Point a live-mode Stripe webhook at the sandbox URL, or the reverse, and every signature check fails. Not because your code is wrong. Because the two sides are configured for different modes entirely.

## A fast way to confirm which of these it is

Send a test event from Stripe's dashboard right after publishing. If it passes now, it was the publish step. If it still 401s, check the URL's mode against the secret's mode next — that's the second most common cause, in our reading of Base44's own support material.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What does Base44's own documentation say causes this?

Base44's support docs list this exact symptom — "My Stripe webhook gets a 401 error" — under their API page's webhook troubleshooting section. Their fix, in order: verify the Stripe-Signature header against the raw request body using your STRIPE_WEBHOOK_SECRET and reject anything that doesn't match, confirm the webhook URL uses the function's exact name, and publish your app so the latest version of that function is actually live.

### Why would the URL be wrong if I copied it from Stripe?

It's usually the reverse: the URL registered in Stripe's dashboard still points at an older function name or an earlier unpublished draft. Base44 functions are versioned by publish, not by save — editing a function and leaving the app unpublished means the webhook endpoint Stripe is calling is still running the old code, which can reject a signature that a newer, fixed version would accept.

### Is there a sandbox vs. live mismatch to check too?

Yes. Base44 exposes separate endpoints for sandbox and live Stripe events (/api/payment-webhooks/stripe vs /api/payment-webhooks/stripe/live). Pointing a live-mode Stripe webhook at the sandbox URL, or vice versa, fails signature verification because each endpoint checks against a different webhook secret — match the mode in Stripe's dashboard to the endpoint you registered.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Bolt.new + Stripe Not Working: The Webhook Cause

Bolt.new-generated backends hit the same raw-body webhook bug as other AI builders. Here's the mechanism and the fix.

### Replit Agent + Stripe Webhook Not Working: Why

Replit Agent apps fail Stripe webhook signature checks for the same structural reason other AI-built apps do.

### Supabase Edge Function Stripe Webhook Errors

Why a Supabase Edge Function Stripe webhook throws a signature or body-parsing error, and the Deno-specific fix.
