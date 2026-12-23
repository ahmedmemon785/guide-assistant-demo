url: https://integrationdoctor.com/blog/nextjs-stripe-webhook-handler-not-firing

By Ahmed Memon

December 17, 2026

2 min read

# Next.js Stripe Webhook Handler Not Firing: The Fix

Stripe is a trademark of Stripe, Inc · Next.js is a trademark of Vercel Inc — shown to identify the tool, not as an endorsement.

"Not firing" usually means one of two different things, and the fix is different for each: either the route genuinely never gets hit, or it gets hit and immediately 400s on signature verification before your event.type branching ever runs.

## First, rule out the signature check

In the App Router, a Route Handler under app/api/webhook/route.ts doesn't use the old Pages Router config.api.bodyParser setting — that option does nothing here. The actual mistake is almost always calling await request.json() before verification:

// Wrong — request.json() consumes the body as parsed JSON, // so constructEvent() no longer has the raw bytes it needs const body = await request.json(); const event = stripe.webhooks.constructEvent( JSON.stringify(body), sig, webhookSecret ); // signature mismatch

// Correct — pass the untouched raw text const rawBody = await request.text(); const event = stripe.webhooks.constructEvent( rawBody, sig, webhookSecret );

## If it never gets hit at all

- Check the endpoint URL registered in the Stripe Dashboard — a stale localhost or an old preview-deployment URL left over from testing is the single most common cause of "nothing happens," with zero error anywhere because Stripe is sending the event somewhere that no longer exists.

- Confirm the file is actually at app/api/webhook/route.ts (or whatever path matches the registered URL) and exports a POST function — Stripe webhooks are always POST, so a handler that only exports GET will 405 silently from Stripe's perspective (it just logs a failed delivery in the Dashboard, which is easy to miss).

## If it's deployed on the Edge runtime

Setting export const runtime = "edge" on the route can break signature verification depending on your Stripe SDK version's crypto implementation on the Edge runtime. Unless you've specifically tested edge-compatible verification for your exact SDK version, set export const runtime = "nodejs" on the webhook route to rule this out as a variable.

## Where to actually look when you're stuck

The Stripe Dashboard's webhook endpoint page shows every delivery attempt, its response code, and the response body your server sent back — including a 400 with the exact signature-mismatch message if that's what's happening. Check that log before adding more logging to your own code; it usually tells you which of the two failure modes above you're actually in within seconds.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Why does my App Router webhook route return a 400 on every request?

Next.js's App Router Route Handlers don't apply the old Pages Router bodyParser config. The usual cause instead is calling request.json() before passing the body to stripe.webhooks.constructEvent — once you call .json(), the raw bytes needed for signature verification are gone. Read the body with request.text() and pass that raw string to constructEvent.

### Why does the route never get hit at all?

Check that the webhook URL registered in the Stripe Dashboard points at the deployed domain, not localhost, and that the route file is actually named route.ts inside the matching folder path under app/api/. A route nested under a dynamic segment or a mismatched HTTP method export (only POST is valid for Stripe webhooks) will silently 404 or 405.

### Does Vercel's Edge Runtime cause problems here?

Yes, if the route is configured to run on the Edge runtime, some Stripe SDK signature-verification code paths relying on Node's crypto module can fail. Set export const runtime = 'nodejs' on the webhook route unless you've specifically confirmed edge-compatible verification works for your Stripe SDK version.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Connect in Laravel: Working Cashier Setup

Working code for Stripe Connect Express accounts in Laravel, what Cashier does not cover, and which charge type splits the payment.

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.
