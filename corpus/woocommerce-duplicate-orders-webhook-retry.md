url: https://integrationdoctor.com/blog/woocommerce-duplicate-orders-webhook-retry

By Ahmed Memon

December 17, 2026

2 min read

# WooCommerce Creating Duplicate Orders on Webhook Retry

WooCommerce is a trademark of Automattic Inc — shown to identify the tool, not as an endorsement.

One payment comes in, and WooCommerce shows two orders for it — same customer, same amount, a minute or two apart. The payment gateway isn't double-charging the customer; it's delivering the same webhook event twice, and the order-creation code doesn't recognize the second delivery as a repeat.

## Why the gateway sends it twice

Stripe (and most gateways) require your webhook endpoint to return a 2xx response within a short timeout window. If your endpoint is slow — a database write, a synchronous email send, an external API call — and misses that window, the gateway assumes delivery failed and retries the same event, often more than once, with exponential backoff. Your processing may have actually succeeded the first time; the retry happens purely because the response was late.

## Why WooCommerce turns that retry into a second order

If the webhook handler's logic is "on a payment-succeeded event, create a WooCommerce order," every delivery of that event creates an order — including retries of an event you already processed. The handler has no way to tell "new payment" from "same payment, delivered again" unless it explicitly checks for that.

## The fix: track the event ID, not just the order

evt_...) or payment intent ID somewhere queryable — a dedicated table or post meta on the order.2. Check before you actAt the top of the handler, before creating or updating anything, look up whether that event ID has already been recorded. If it has, return a 2xx immediately and do nothing else.3. Respond fast, process afterRecord the event ID and return the 2xx response first. Do slower work — order confirmation emails, inventory adjustments, notifications — after responding, not before, so a slow downstream step can't cause a timeout-triggered retry in the first place.

## A pattern worth checking first

A synchronous confirmation email sent inside the same request that creates the order, before the handler responds to the gateway, is one of the most common ways this timeout gets triggered — a slow SMTP connection alone can push total handler time past the gateway's retry window even when the order logic itself is fast. Moving any email, notification or non-essential write to run after the 2xx response removes that risk regardless of what's causing the slowness.

Want to see exactly what changed between two deliveries of the same event? Paste both payloads into the diff checker.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Why does my payment gateway send the same webhook event more than once?

Stripe and most gateways retry a webhook delivery whenever your endpoint doesn't return a 2xx response within their timeout window, even if your code actually finished processing the event. Slow database writes, an unhandled exception after the order is created, or a slow email send are common causes of a late or missing 2xx.

### Why does WooCommerce create a second order instead of updating the first?

If the webhook handler creates a new WooCommerce order every time it receives a 'payment succeeded' event, rather than first checking whether an order already exists for that specific Stripe event ID or payment intent ID, a retried event produces a duplicate order with its own order number.

### What's the actual fix?

Store the gateway's event ID (not just the order ID) the first time you process it, and check for that ID before creating anything on every retry. Return a 2xx immediately once the event is recorded, then do slower work (emails, inventory updates) after responding, not before.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### WooCommerce Payment Gateway Integration: Checklist

The failure checklist we use to diagnose a broken WooCommerce payment gateway integration, in the order that actually finds the cause.

### WooCommerce Stripe Checkout Not Working: Causes

Why a WooCommerce Stripe checkout fails at payment rather than at cart, and the specific settings that usually cause it.
