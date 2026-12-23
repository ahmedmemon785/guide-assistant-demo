url: https://integrationdoctor.com/blog/stripe-webhook-idempotency-keys-explained

By Ahmed Memon

December 17, 2026

2 min read

# Stripe Webhook Idempotency Keys Explained (Real Code)

Stripe is a trademark of Stripe, Inc · Laravel is a trademark of Taylor Otwell — shown to identify the tool, not as an endorsement.

"Idempotency key" and "webhook deduplication" get used interchangeably in a lot of forum answers, and they're not the same mechanism. Mixing them up is how a correctly-idempotent API call still ends up producing a duplicate order.

## What an idempotency key actually does

When you create a charge or a PaymentIntent, you can pass an Idempotency-Key header. If your network call times out and you retry it with the same key, Stripe recognizes the retry and returns the original result instead of creating a second charge. This protects your outbound requests to Stripe. It has no effect on anything Stripe sends to you.

$stripe->paymentIntents->create( ['amount' => 2000, 'currency' => 'usd', ...], ['idempotency_key' => $orderUuid] // same key on retry = safe );

## Webhook deduplication is a separate problem you own

An inbound webhook delivery has no such protection built in. Stripe, and most gateways, will redeliver an event if your endpoint doesn't return a 2xx in time. The retried delivery is a completely separate HTTP request. No header makes your server ignore it automatically — you have to record that you've already processed event.id yourself, before doing anything else with the event.

## Why "check if it exists, then create" isn't enough

The obvious-looking fix — query for an existing order before creating one — has a race window. Two near-simultaneous deliveries of the same event can both pass the "does this exist yet?" check before either one finishes writing, and you end up with two orders anyway. The fix is a database-level unique constraint on the event ID itself, so the second write fails as a constraint violation instead of racing silently:

Schema::create('processed_webhook_events', function (Blueprint $table) { $table->string('event_id')->unique(); $table->timestamp('processed_at'); }); // in the handler, before doing any real work: try { ProcessedWebhookEvent::create(['event_id' => $event->id, 'processed_at' => now()]); } catch (UniqueConstraintViolationException $e) { return response('already processed', 200); // not an error — just a retry }

## A real implementation, not just the pattern

digisysalpha/laravel-webhook-idempotency on Packagist implements exactly this — a unique-indexed events table, a middleware that checks it before your handler runs, and a configurable retention window so the table doesn't grow forever. It's a small, readable package rather than a framework, which makes it a reasonable thing to read through even if you end up writing your own version for your specific stack.

Need a key for the outbound side right now? Use the idempotency key generator — it can derive a deterministic key from your order ID so retries reuse the same one.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Is a Stripe idempotency key the same thing as deduplicating a webhook?

No, and this mix-up causes real bugs. An Idempotency-Key header on an outbound API request (like creating a charge) stops Stripe's servers from double-executing that specific request if you retry it. It has nothing to do with webhooks. Deduplicating an inbound webhook delivery is a separate problem you solve yourself, by recording the event's own id before acting on it.

### Why can't I just check if the order already exists before creating one?

Two webhook deliveries for the same event can arrive close enough together that both requests pass that check before either has finished writing the order. The check-then-act pattern has a race window. The fix is a unique constraint at the database level on the event ID itself, so the second insert fails loudly instead of silently racing.

### Is there a working example of this?

Yes — laravel-webhook-idempotency (digisysalpha/laravel-webhook-idempotency on Packagist) stores each processed event ID in its own table with a unique index before the handler runs, and skips re-processing on any retry. It's a real package you can install and read, not a theoretical pattern.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Connect in Laravel: Working Cashier Setup

Working code for Stripe Connect Express accounts in Laravel, what Cashier does not cover, and which charge type splits the payment.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.

### Webhook Timeout vs. Retry Storm: What's Different

A slow webhook handler and a genuine retry storm look similar in your logs but need different fixes. Here's how to tell which one you have.
