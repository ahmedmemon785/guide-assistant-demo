url: https://integrationdoctor.com/blog/webhook-timeout-vs-retry-storm

By Ahmed Memon

December 17, 2026

2 min read

# Webhook Timeout vs. Retry Storm: What's Different

Stripe is a trademark of Stripe, Inc — shown to identify the tool, not as an endorsement.

From inside your error logs, these look the same: lots of failed or slow webhook requests at once. They aren't. Different root causes, and the fix for one can make the other worse.

## Timeout: one event, taking too long

Your handler does real work before returning a 2xx — a database write, an email send, a call to another API. If that work is slow enough, the sender's own timeout fires first, and it retries that one event. Watch the pattern: the same event ID appears again a few times, each attempt slow, rather than a sudden flood.

## Retry storm: many events, compounding

A storm usually starts from a timeout problem that wasn't fixed. Every retry also times out, so the sender keeps resending — and meanwhile new events keep arriving on top of the backlog. This is especially common right after a deploy or an outage, when a queue of events that built up while your endpoint was down all get delivered or retried together. Now you're processing, and failing, many distinct event IDs at once, not one.

## How to tell which one you're looking at

Count distinct event IDs in a short window of your logs. That one number tells you which problem you have. A handful of repeats of the same ID, each slow, is a timeout problem at the handler level. Many different IDs failing or queuing simultaneously is a storm — usually tied to a specific moment: a deploy, a database outage, a dependency going down.

## The real fix versus what just hides it

Verify the signature. Record the event ID. Respond with a 2xx — before doing the slow work, which gets handed to a background queue job instead. That fixes both problems at the root: no event is ever slow to acknowledge, so there's nothing for the sender to retry in the first place.

Simply raising your server's timeout, or adding more server instances behind a load balancer, treats the symptom instead. It can make a storm worse, not better. More capacity to accept slow requests just means more slow requests pile up concurrently, instead of failing fast and clearing the queue.

// webhook handler, structured to never be slow to acknowledge app.post('/webhook', rawBodyMiddleware, async (req, res) => { const event = verifySignature(req); // fast, synchronous if (alreadyProcessed(event.id)) return res.sendStatus(200); // idempotency check await queue.push('process-webhook-event', event); // hand off, don't await the real work res.sendStatus(200); // acknowledge immediately });

Checking your own retry settings? Run them through the retry backoff calculator to see the delay schedule and whether it risks a storm.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What does a 'webhook timeout' actually mean versus a 'retry storm'?

A timeout is a single event taking too long to acknowledge — your handler is doing slow work before returning a 2xx, so the sender gives up and retries that one event. A retry storm is what happens next if every retry also times out: the sender keeps resending the same event (and often others queued behind it) faster than you can process any of them, compounding load on an already-struggling system.

### How do I tell which one I'm looking at in my logs?

Count distinct event IDs in a short window. A handful of the same event ID repeating slowly, each with a timeout, is a timeout problem at the handler level. Many different event IDs all failing or queuing at once, especially right after a deploy or an outage, is a storm — usually triggered by a backlog of queued events all being delivered or retried together once your endpoint comes back up.

### What actually fixes a storm, versus what just hides it?

Respond 2xx immediately after validating the signature and recording the event ID, then do the real work asynchronously (a queue job) — this fixes the root cause. Simply increasing your server's timeout or adding more instances behind a load balancer treats the symptom and can make a storm worse by letting more slow requests pile up at once instead of failing fast.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Connect in Laravel: Working Cashier Setup

Working code for Stripe Connect Express accounts in Laravel, what Cashier does not cover, and which charge type splits the payment.

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.
