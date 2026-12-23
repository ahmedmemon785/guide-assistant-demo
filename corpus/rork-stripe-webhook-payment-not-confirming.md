url: https://integrationdoctor.com/blog/rork-stripe-webhook-payment-not-confirming

By Ahmed Memon

December 17, 2026

2 min read

# Rork + Stripe: Payment Confirms but App Doesn't Update

Stripe shows the charge. Your Rork app doesn't. No ticket, no order, nothing. The customer paid, and as far as your database is concerned, nothing happened. Rork's own build guides flag this exact bug by name, which makes it worth reading closely.

## The mistake Rork's own guides warn about

Two of Rork's published guides — an event-ticketing app and a restaurant-ordering app — both call out the same thing: issuing the ticket, the order, or the unlocked content from the "payment finished" screen inside the app, instead of from the Stripe webhook. That screen's code can simply never run. The app gets closed. The connection drops. The screen crashes. The money is already gone from the customer's card either way.

// the pattern Rork's own docs tell you to avoid function onPaymentScreenSuccess() { createOrder(); // only runs if this exact screen finishes executing } // what they actually recommend // Server function: // "Only create the ticket and its QR code after Stripe // confirms payment through a webhook."

The webhook is the only party in this chain that both sides agree on. Stripe fires it when the charge actually settles — not when your UI thinks it's done.

## Where the Stripe secret key is supposed to live

Rork's docs put it under More, then Secrets, marked server-side, read only by a server function. If payments are failing with something that looks like an authentication error rather than a missing-event error, check whether an earlier AI prompt pasted the secret key directly into client-side app code. It's a common vibe-coding mistake across builders, not unique to Rork, but worth ruling out before you go looking for a webhook bug that isn't there.

## What to actually tell the AI builder

Name the webhook as the trigger in the prompt itself, not the payment screen. Rork's own documented example reads: "Create the payment from a server function with STRIPE_SECRET_KEY. Only create the ticket and its QR code after Stripe confirms payment through a webhook." If your generated code instead finalizes the order inside the same function that starts the PaymentIntent, split it. The webhook finishes the job. The initiating call never should.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What's the actual mistake, according to Rork's own guides?

Rork's published build guides (for an event-ticketing app and a restaurant-ordering app) both flag the same bug by name: issuing the ticket, order, or unlocked content from the "payment finished" screen in the app, instead of from the Stripe webhook. A user can close the app, lose connectivity, or have the screen crash after paying but before that screen's code runs — the webhook is the only signal your backend can actually trust that money arrived.

### Where does the Stripe secret key live in a Rork project?

Under More, then Secrets, marked server-side. Rork's own docs are explicit that only a server function should ever read it — a client-side AI prompt that embeds the secret key directly in app code is a real, repeatedly-seen mistake in vibe-coded projects, not a Rork-specific one, but it's worth checking for if payments are failing with an authentication error rather than a missing-event one.

### What should the actual prompt to the AI builder say?

Name the webhook explicitly as the trigger, not the payment screen. Rork's own documented example: "Create the payment from a server function with STRIPE_SECRET_KEY. Only create the ticket and its QR code after Stripe confirms payment through a webhook." If your generated code instead creates the record inside the same function that initiates the Stripe PaymentIntent, that's the bug — split it so the webhook, not the initiating call, is what finalizes anything.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Bolt.new + Stripe Not Working: The Webhook Cause

Bolt.new-generated backends hit the same raw-body webhook bug as other AI builders. Here's the mechanism and the fix.

### Replit Agent + Stripe Webhook Not Working: Why

Replit Agent apps fail Stripe webhook signature checks for the same structural reason other AI-built apps do.

### Supabase Edge Function Stripe Webhook Errors

Why a Supabase Edge Function Stripe webhook throws a signature or body-parsing error, and the Deno-specific fix.
