url: https://integrationdoctor.com/blog/paypal-ipn-not-working-webhooks-migration

By Ahmed Memon

December 26, 2026

2 min read

# PayPal IPN Not Working? Migrate to Webhooks

PayPal is a trademark of PayPal, Inc — shown to identify the tool, not as an endorsement.

If IPN notifications that used to arrive reliably have started arriving late, incomplete, or not at all — with no change on your own server — treat that as a sign to migrate to PayPal's webhooks, not a bug to chase in your own code. PayPal's documentation still describes IPN, but steers new integrations toward webhooks, and reports of IPN quietly degrading for existing integrations are consistent with a mechanism being wound down rather than actively maintained.

## What's structurally different

txn_type field names the eventNamed event types like PAYMENT.CAPTURE.COMPLETED, PAYMENT.CAPTURE.DENIED

## Migrating without downtime

Register the webhook endpoint and event types in your PayPal app's dashboard, implement and test signature verification against PayPal's webhook simulator, and run both IPN and webhooks in parallel — logging which events each one delivers for the same transactions — before removing the IPN listener. This parallel period is the only reliable way to confirm your webhook event-type mapping actually covers everything your IPN handler used to catch.

## Don't assume a 1:1 event mapping

IPN's txn_type values and webhook event names don't correspond one to one. Map and test each payment flow you actually use — one-time payment, subscription charge, refund, dispute/chargeback — individually against the new webhook events, rather than assuming the migration is a drop-in replacement for your existing IPN switch statement.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Is IPN actually gone, or just discouraged?

PayPal's own developer documentation still describes IPN but explicitly steers new integrations to webhooks instead, and integrators have reported IPN notifications silently stopping or arriving incomplete for some accounts. Treat 'IPN stopped working with no code change on my side' as a sign to migrate, not a bug to chase in your own code.

### What's structurally different about PayPal webhooks versus IPN?

IPN posts form-encoded data to a URL you register once in account settings, with no per-message signature — you verify authenticity by posting the data back to PayPal and checking for a plain-text 'VERIFIED' response. Webhooks send JSON with a cryptographic signature in the headers (PAYPAL-TRANSMISSION-SIG and related headers) that you verify locally via PayPal's SDK or API, without a round-trip callback.

### Will I lose any event types moving from IPN to webhooks?

The event names and payload shapes are different, not a 1:1 mapping — e.g. IPN's txn_type values become PAYMENT.CAPTURE.COMPLETED-style webhook event names. Map your existing IPN event handling to the equivalent webhook event types individually rather than assuming a drop-in replacement; test each payment flow (one-time, subscription, refund, dispute) separately after migrating.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Mercado Pago Webhook Signature Validation Failing

Why Mercado Pago's x-signature check fails, the exact manifest format it expects, and the idempotency step most integrations skip.
