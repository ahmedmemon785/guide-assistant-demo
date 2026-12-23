url: https://integrationdoctor.com/blog/stripe-webhook-signature-verification-failed

By Ahmed Memon

December 17, 2026

2 min read

# Stripe Webhook Signature Verification Failed: Real Fixes

Stripe is a trademark of Stripe, Inc — shown to identify the tool, not as an endorsement.

Stripe sends every webhook with a Stripe-Signature header, and your server is expected to recompute the same HMAC and compare it. When that comparison fails, Stripe's SDK throws StripeSignatureVerificationError, usually with a message like "No signatures found matching the expected signature for payload". The event is real in almost every case; the failure is in how your server read the request body before it reached the verification call.

Want to test your own secret, header and payload against this logic right now? Use the Stripe webhook signature verifier — it runs the same HMAC check in your browser, nothing is sent anywhere.

## The one rule that explains most of these failures

stripe.webhooks.constructEvent(payload, signature, secret) needs the exact raw bytes Stripe sent, not a parsed-then-reserialized version of them. The instant anything in your request pipeline parses the body into JSON and hands your handler that object instead of the original string/buffer, the signature check is comparing against bytes that no longer exist.

## Symptom table by framework

app.use(express.json()) runs before the webhook routeMount express.raw({type: "application/json"}) on the webhook route specifically, before any global JSON parser touches itNext.js (App Router)Handler calls request.json() before verificationCall await request.text() and pass that raw string to constructEventLaravelController rebuilds the payload from $request->input() or $request->all() instead of using the raw bodyPass $request->getContent() to constructEvent. If Stripe shows a 419 response instead, that is Laravel's CSRF check: exclude the webhook route from itPython (Flask/FastAPI)Handler reads request.json (parsed) instead of request.data/request.body()Pass the raw bytes (request.get_data() in Flask, await request.body() in FastAPI) to construct_event

## Two causes that have nothing to do with raw bodies

- Wrong secret for the mode: a test-mode signing secret (whsec_... shown under test-mode endpoints) will never verify a live-mode event, and vice versa. Each endpoint in the Stripe Dashboard has its own secret — confirm you copied the one for the endpoint and mode actually receiving traffic.

- A proxy or CDN rewriting the body: some reverse proxies re-encode or re-chunk the request body (gzip re-compression, charset normalization). If signature verification fails only in production and never locally, check what sits in front of your app that doesn't exist in your local setup.

## How to confirm which one you've got, in under five minutes

Log the raw body's byte length and the first 50 characters immediately inside the route handler, before any parsing. Then log them again immediately before the call to constructEvent. If the two don't match, something between request entry and verification is touching the body — that's your bug, independent of which framework you're on.

## If the signature passes but webhook delivery still fails

Once verification works, the next problems are about delivery, not signing. Open the endpoint in the Stripe Dashboard and look at its recent delivery attempts; each one shows the HTTP status your server returned and the response body.

- Non-2xx responses: Stripe treats anything other than a 2xx as a failed delivery and retries it with increasing delays, for up to three days in live mode. A handler that throws after verification, or returns 500 because a database call failed, will be retried and can process the same event more than once.

- Slow handlers: do the minimum inside the request (verify, store the event, return 200) and move slow work to a queue. A handler that runs long enough to time out is recorded as a failure even if the work eventually finished.

- Wrong endpoint URL: a redirect (http to https, or a trailing slash) or a staging URL still registered in live mode means events never reach the route you are debugging.

- Old timestamp: the signature header includes a timestamp, and the official libraries reject events older than a tolerance window (five minutes by default). A server clock that has drifted can look exactly like a bad signature.

After fixing the cause, you can resend a failed event from the Dashboard instead of waiting for the next retry. Make sure your handler is safe to run twice, since retries and manual resends deliver the same event ID again.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What does 'No signatures found matching the expected signature for payload' mean?

Stripe recomputes an HMAC over the exact raw request body and compares it to the Stripe-Signature header. If your framework has already parsed, re-serialized, or modified the body before your handler sees it, the bytes no longer match and verification fails, even though the webhook itself is genuine.

### Does this mean the webhook is fake or an attack?

Almost never. In the vast majority of real cases this is a raw-body handling bug in the receiving app, not a forged request. Check your framework's body parsing before suspecting an attacker.

### Will using the wrong webhook secret cause this error?

Yes. A test-mode secret (whsec_...) used against a live-mode endpoint (or vice versa) produces the same signature mismatch error. Confirm you're using the secret shown for the specific endpoint and mode that's actually receiving the event.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Connect in Laravel: Working Cashier Setup

Working code for Stripe Connect Express accounts in Laravel, what Cashier does not cover, and which charge type splits the payment.

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.
