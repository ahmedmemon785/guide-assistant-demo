url: https://integrationdoctor.com/blog/stripe-api-rate-limits-retry-strategy

By Ahmed Memon

December 17, 2026

2 min read

# Stripe API Rate Limits: Real Numbers and Retries

Stripe is a trademark of Stripe, Inc — shown to identify the tool, not as an endorsement.

These numbers come directly from Stripe's own rate-limits documentation, since the actual figures get misquoted often enough in forum threads to be worth stating plainly.

## Why you can get rate-limited well under 100/sec

The 100-req/sec figure is a global ceiling, not a per-endpoint allowance — most individual endpoints cap at 25/sec regardless of your total traffic. And the 50 in-progress concurrency limit means a batch of slow requests (waiting on a slow downstream call, for example) can trigger throttling even when your requests-per-second number looks comfortably low, because concurrency counts requests that haven't finished yet, not just new ones arriving.

## A retry strategy that doesn't make it worse

On a 429 response, retry with exponential backoff plus jitter — a small random delay added to each retry interval. Fixed-interval retries across many concurrent processes tend to synchronize into a new burst that re-triggers the same limit a moment later, which is a common way a brief rate-limit event turns into a sustained one.

// conceptual shape, not tied to one language let delay = baseDelayMs; for (attempt of retries) { try { return await stripeCall(); } catch (err) { if (err.statusCode !== 429) throw err; await sleep(delay + random(0, jitterMs)); delay *= 2; } }

Stripe's official SDKs already implement retry logic with backoff by default. Unless you have a specific reason to replace it, use the SDK's built-in retry behavior rather than writing a custom loop — a hand-rolled retry is one of the more common places a well-meaning fix quietly introduces the exact retry-storm pattern covered in our post on timeouts versus retry storms.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What are Stripe's actual rate limits?

Per Stripe's own rate-limits documentation: the global API rate limit in live mode is 100 requests per second, with a default concurrency limit of 50 in-progress requests at once. Sandbox (test) mode is lower, at 25 requests per second. Most individual endpoints share a separate 25-requests-per-second ceiling unless Stripe's docs note otherwise for that specific endpoint.

### Why do I get rate-limited well under 100 requests per second?

The global number is a ceiling, not a guarantee — many endpoints cap lower (25/sec) regardless of your overall traffic, and the 50 in-progress concurrency limit means a batch of slow requests (not just a high request rate) can trigger throttling even at modest requests-per-second.

### What's a retry strategy that won't make this worse?

Exponential backoff with jitter on a 429 response — retrying at a fixed interval across many concurrent processes synchronizes your own retries into a new burst that re-triggers the same limit. Stripe's official SDKs include built-in retry logic with backoff for exactly this reason; use it rather than writing a custom retry loop unless you have a specific reason not to.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Connect in Laravel: Working Cashier Setup

Working code for Stripe Connect Express accounts in Laravel, what Cashier does not cover, and which charge type splits the payment.

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Webhook Timeout vs. Retry Storm: What's Different

A slow webhook handler and a genuine retry storm look similar in your logs but need different fixes. Here's how to tell which one you have.
