url: https://integrationdoctor.com/blog/supabase-edge-function-stripe-webhook-errors

By Ahmed Memon

December 17, 2026

2 min read

# Supabase Edge Function Stripe Webhook Errors

Supabase is a trademark of Supabase, Inc — shown to identify the tool, not as an endorsement.

Supabase Edge Functions run on Deno, not Node. Two Deno-specific details cause most Stripe webhook failures here — and this hits hand-written functions too, not just AI-generated ones.

## 1. Reading the body before verification

Calling await req.json() to inspect the payload — for logging, or to route by event type before verifying — consumes the request body stream. Once that's done, there's no raw body left to pass to the signature check. Read the raw text instead. Don't touch it before verification:

// Wrong const body = await req.json(); // body stream consumed const event = await stripe.webhooks.constructEventAsync( JSON.stringify(body), sig, secret ); // signature mismatch // Correct const rawBody = await req.text(); // untouched raw string const event = await stripe.webhooks.constructEventAsync( rawBody, sig, secret );

## 2. Using the sync method instead of the async one

Stripe's Node SDK offers constructEvent, a synchronous method, because Node's crypto module can run synchronously. Deno can't do that. Its SubtleCrypto API is promise-based, with no synchronous equivalent available to the SDK. That's why Stripe's SDK exposes constructEventAsync specifically for this environment. Using the sync version in an Edge Function either throws immediately or fails the signature check silently, depending on the SDK version you've pulled in.

import Stripe from 'npm:stripe'; const stripe = new Stripe(Deno.env.get('STRIPE_SECRET_KEY')!, { apiVersion: '2026-01-01', httpClient: Stripe.createFetchHttpClient(), // required on Deno — no Node http agent }); Deno.serve(async (req) => { const sig = req.headers.get('stripe-signature')!; const rawBody = await req.text(); const event = await stripe.webhooks.constructEventAsync( rawBody, sig, Deno.env.get('STRIPE_WEBHOOK_SECRET')! ); // handle event.type ... return new Response(JSON.stringify({ received: true }), { status: 200 }); });

Note the explicit httpClient: Stripe.createFetchHttpClient() line. Stripe's SDK defaults to a Node-specific HTTP client that doesn't exist on Deno. Omit it, and you get a second, separate way the same kind of function can fail on Edge Functions specifically.

## How this relates to the Lovable-specific post

Lovable's generated backends commonly run on Supabase Edge Functions, so our Lovable + Stripe post covers one specific case of this exact underlying issue. This post is the general version, for anyone hitting it in a hand-written or differently-generated Edge Function.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Why does constructEvent throw inside a Supabase Edge Function specifically?

Supabase Edge Functions run on Deno, and the common mistake is calling req.json() to inspect the payload (for logging, or to route by event type) before passing the body to stripe.webhooks.constructEventAsync. Once req.json() runs, the raw body stream is consumed — you need req.text() to get the raw string, and you need the async variant of constructEvent, since Deno's crypto APIs are async where Node's are sync.

### Why constructEventAsync and not constructEvent?

Stripe's Node SDK's synchronous constructEvent relies on Node's crypto module running synchronously. Deno's SubtleCrypto API is promise-based, so Stripe's SDK exposes a separate async method specifically for Deno/edge runtimes — using the sync version in an Edge Function either throws immediately or silently fails the signature check depending on the SDK version.

### Is this the same root cause as the Lovable-specific issue you've written about?

Yes — Lovable's generated backends commonly run on Supabase Edge Functions, so that post covers one specific case of this same underlying Deno/raw-body issue. This post covers the general Edge Function case for anyone hitting it outside a Lovable-generated project specifically.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Bolt.new + Stripe Not Working: The Webhook Cause

Bolt.new-generated backends hit the same raw-body webhook bug as other AI builders. Here's the mechanism and the fix.

### Replit Agent + Stripe Webhook Not Working: Why

Replit Agent apps fail Stripe webhook signature checks for the same structural reason other AI-built apps do.

### Why AI-Built Apps' Payment Webhooks Fail Silently

Lovable, Bolt.new, Replit and Cursor apps share one webhook failure pattern. Here's the mechanism, how to spot it, and how to fix it.
