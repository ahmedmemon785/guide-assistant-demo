url: https://integrationdoctor.com/blog/replit-stripe-webhook-not-working

By Ahmed Memon

December 17, 2026

2 min read

# Replit Agent + Stripe Webhook Not Working: Why

Replit Agent's default Express scaffolds have the same structural issue we see across AI code generators. app.use(express.json()) gets registered once, near the top of the file, before any individual route is declared — including the Stripe webhook route.

## Why this specifically breaks the signature check, not the rest of the app

Every other route in a typical generated app wants a parsed JSON body, so the global parser looks correct everywhere except one place. That place is the webhook route, where Stripe needs to hash the literal bytes it sent and compare that hash to the Stripe-Signature header. Once Express has parsed and discarded the original buffer, there's no way to get it back. Re-stringifying the parsed object doesn't guarantee a byte-for-byte match.

## The fix, in Express middleware order

const app = express(); // 1. Webhook route gets RAW body, registered first app.post('/webhook', express.raw({ type: 'application/json' }), (req, res) => { const event = stripe.webhooks.constructEvent( req.body, req.headers['stripe-signature'], process.env.STRIPE_WEBHOOK_SECRET ); res.json({ received: true }); }); // 2. Global JSON parser for everything else, registered after app.use(express.json());

Check the order in your own project. If the webhook route is declared after app.use(express.json()), moving it above that line — or scoping the json parser to skip /webhook — resolves the signature mismatch without touching anything else in the app.

## Where to check if this still doesn't fix it

- Confirm the webhook secret matches the endpoint. Your Replit environment variables need the signing secret for the specific endpoint URL registered in Stripe — a secret copied from a different endpoint, or from test mode while the app runs in live mode, produces the identical "signature verification failed" error with no other symptom.

- Check which URL is actually registered. It should be the Replit deployment's public URL, not a dev-only preview URL — a preview URL that stops running when the editor closes will silently drop all future deliveries.

## Honest limit on this post

The body-parser-order cause is documented Express behavior, and it matches what we see across generated Node backends generally. What we haven't done is reproduce it against a specific live Replit Agent project end to end. If the fix above doesn't resolve your case, send us the server file and we'll check the actual middleware order.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Why does a Replit-generated Express server break on Stripe webhooks specifically?

Replit Agent's default scaffolds apply app.use(express.json()) at the top of the server file, before any route is registered. Every route, including your webhook route, receives an already-parsed body object instead of the raw bytes Stripe's signature check requires.

### What's the fix, specifically for an Express app on Replit?

Register the webhook route's raw-body middleware before the global JSON parser, or scope the JSON parser to exclude that one path: app.use('/webhook', express.raw({type: 'application/json'})) placed before app.use(express.json()) in the middleware chain. Order matters — Express applies middleware in registration order, not by specificity.

### Is this verified against a real Replit project?

The underlying cause (global body-parser order) is a documented Express behavior, not a guess, and it's consistent with every AI-scaffolded Node backend we've checked. We haven't run this exact fix against a live Replit deployment with your specific file layout — if the standard fix above doesn't resolve it, send your server entry file and we'll check the actual registration order.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Bolt.new + Stripe Not Working: The Webhook Cause

Bolt.new-generated backends hit the same raw-body webhook bug as other AI builders. Here's the mechanism and the fix.

### Supabase Edge Function Stripe Webhook Errors

Why a Supabase Edge Function Stripe webhook throws a signature or body-parsing error, and the Deno-specific fix.

### Why AI-Built Apps' Payment Webhooks Fail Silently

Lovable, Bolt.new, Replit and Cursor apps share one webhook failure pattern. Here's the mechanism, how to spot it, and how to fix it.
