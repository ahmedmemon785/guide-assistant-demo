url: https://integrationdoctor.com/blog/mercado-pago-webhook-signature-validation-failing

By Ahmed Memon

December 17, 2026

2 min read

# Mercado Pago Webhook Signature Validation Failing

Mercado Pago is a trademark of MercadoLibre, Inc — shown to identify the tool, not as an endorsement.

Mercado Pago's webhook signature uses a manifest-string format that's easy to get subtly wrong — the hash will compute successfully either way, it'll just never match, which looks identical to "the secret is wrong" even when the secret is correct.

## What's actually in the header

The x-signature header looks like ts=1700000000,v1=abc123.... You split out ts and v1, then rebuild a manifest string in this exact order:

id:<data.id>;request-id:<x-request-id>;ts:<ts>;

— omitting any segment entirely if that value wasn't present in the request (don't leave an empty placeholder). Compute HMAC-SHA256(secret, manifest) in hex and compare it to v1 using a constant-time comparison.

## Where this usually breaks

- Wrong secret: three different credentials look interchangeable here. They aren't. The signature secret comes from the webhook configuration page in your integration settings — not your API access token, not your client secret. Only one of them validates signatures.

- URL-decoding something that should stay raw: if your framework automatically URL-decodes query parameters (like data.id in the query string) before you read it for the manifest, and the raw value contained characters that got decoded differently than Mercado Pago encoded them, the manifest string won't match what Mercado Pago computed on their side.

- Manifest field order or punctuation: the colons, semicolons, and field order in the manifest string are exact — copying a slightly different format from an outdated code sample is a common, hard-to-spot cause.

## Don't trust the notification body — look the resource up

Treat the notification as a signal, not as data. That's what Mercado Pago's own documentation recommends: once the signature validates, use the included resource ID to call the Payments API and fetch the current, authoritative state, rather than acting on whatever fields happen to be in the notification body. Notifications can arrive out of order or be repeated, so design the handler to be safe either way — the same idempotency problem covered in our general webhook idempotency post applies here too, just with Mercado Pago's own resource/event ID instead of Stripe's.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### What does Mercado Pago's x-signature header actually contain?

A string formatted as ts=<timestamp>,v1=<hash>. You rebuild a manifest string as id:<data.id>;request-id:<x-request-id>;ts:<ts>; (omitting any piece that wasn't present in the notification), compute HMAC-SHA256 of that manifest using your webhook secret, and compare it to v1 in constant time. If you build the manifest with the wrong field order, extra whitespace, or a URL-decoded value that should have stayed raw, the hash will never match.

### Where do I get the secret used to validate the signature?

From the webhook configuration page in your Mercado Pago integration settings, not from your API access token or client secret — these are different credentials. The signature secret doesn't expire automatically, but it's worth rotating periodically by clicking Reset on that page.

### Should I trust the payment data included in the notification body?

No — Mercado Pago's own documentation recommends treating the notification only as a signal that something changed, then calling the Payments API with the resource ID to fetch the current authoritative state before acting on it. The notification body is not guaranteed to reflect the final state, and notifications can arrive out of order or be repeated.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### PayPal IPN Not Working? Migrate to Webhooks

PayPal's legacy IPN mechanism is being phased out in favor of webhooks. What actually changes, and how to migrate without downtime.
