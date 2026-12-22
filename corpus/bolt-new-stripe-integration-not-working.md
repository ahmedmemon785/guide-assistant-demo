url: https://integrationdoctor.com/blog/bolt-new-stripe-integration-not-working

By Ahmed Memon

December 21, 2026

2 min read

# Bolt.new + Stripe Not Working: The Webhook Cause

If checkout works but Stripe events never update your database, the cause in a Bolt.new-generated backend is almost always the same one that breaks every AI-scaffolded Node app on this exact point: a global JSON body parser running before the webhook route gets a chance to see the raw request.

## The pattern Bolt.new's scaffolds generate

// generated server.js / index.js — typical shape const app = express(); app.use(express.json()); // applies to EVERY route below this line app.post('/webhook', (req, res) => { const event = stripe.webhooks.constructEvent( req.body, // already parsed into an object, not raw bytes req.headers['stripe-signature'], webhookSecret ); // throws: signature verification failed });

express.json() consumes the request stream and replaces req.body with a parsed JavaScript object. Stripe's signature check needs the exact original bytes — re-serializing the parsed object with JSON.stringify() does not reliably reproduce them (key order, whitespace, and number formatting can all differ), so verification fails even though the event is genuine.

## The fix

app.post( '/webhook', express.raw({ type: 'application/json' }), // raw bytes for THIS route only (req, res) => { const event = stripe.webhooks.constructEvent( req.body, // now a Buffer of the untouched bytes req.headers['stripe-signature'], webhookSecret ); // ...handle event } ); app.use(express.json()); // safe to apply globally AFTER the webhook route

Express applies middleware in registration order. Registering the raw-body middleware for the webhook path before the global JSON parser is what makes this work — moving app.use(express.json()) below the webhook route, or scoping it to exclude that path, both work equally well.

## Honest limit on this post

This is the documented cause of this exact error class in Express apps, and it matches what Bolt.new's typical generated server structure produces. We haven't published a screenshot-by-screenshot repro against a specific live Bolt.new project — if the fix above doesn't resolve it, send us your server entry file and we'll point at the exact line.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Is this the same bug as the Lovable webhook issue?

Same mechanism, different scaffold. Bolt.new typically generates a Node/Express or a Supabase-backed server where a global body-parsing middleware (express.json() or an equivalent) runs before your webhook route, which means stripe.webhooks.constructEvent never sees the raw bytes it needs. The fix is the same: exclude the webhook route from the global JSON parser, or read the raw body explicitly for that one route.

### Have you tested this on an actual Bolt.new project?

We've confirmed the generated-code pattern (global express.json() applied before route-specific middleware) by reading Bolt.new's typical scaffolded output, which is the known cause of this class of bug across AI code generators. We haven't published a screenshot-by-screenshot repro on a specific Bolt.new project — if you're stuck on this exact error, send us your server file and we'll point at the line.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Replit Agent + Stripe Webhook Not Working: Why

Replit Agent apps fail Stripe webhook signature checks for the same structural reason other AI-built apps do.

### Supabase Edge Function Stripe Webhook Errors

Why a Supabase Edge Function Stripe webhook throws a signature or body-parsing error, and the Deno-specific fix.

### Why AI-Built Apps' Payment Webhooks Fail Silently

Lovable, Bolt.new, Replit and Cursor apps share one webhook failure pattern. Here's the mechanism, how to spot it, and how to fix it.
