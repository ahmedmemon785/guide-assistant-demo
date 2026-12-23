url: https://integrationdoctor.com/blog/woocommerce-payment-gateway-integration-service

By Ahmed Memon

December 17, 2026

2 min read

# WooCommerce Payment Gateway Integration: Checklist

WooCommerce is a trademark of Automattic Inc — shown to identify the tool, not as an endorsement.

This is the checklist we actually run through when diagnosing a broken WooCommerce payment gateway integration, in the order that tends to find the cause fastest. Checkout itself — the part that gets tested before launch — is rarely where the real problem lives.

## 1. Is the webhook/IPN notification actually arriving?

Check the gateway's own dashboard delivery log before touching any code. If the gateway shows the notification as delivered with a non-2xx response, the problem is on the WooCommerce side (signature check, nonce, or a PHP error in the handler). If the gateway shows no delivery attempt at all, the registered callback URL is wrong — commonly left pointed at a staging domain after a site migrated to production.

## 2. Currency and amount formatting

Some gateways expect amounts in the currency's smallest unit (cents), others expect a decimal value — mixing this up either overcharges by 100x or undercharges to near zero, and WooCommerce's own order total display can mask the bug if only the gateway-side amount is wrong. Confirm the exact unit the specific gateway's API expects; don't assume it matches the last gateway you integrated.

## 3. A caching or security plugin blocking the callback

Page-caching plugins that don't exclude the WooCommerce checkout/webhook endpoints, and security plugins with aggressive bot-blocking, can both silently drop the gateway's incoming notification. This shows up as "it worked when I tested it, then stopped randomly" — check whether a caching or firewall plugin was added or updated around when the failures started.

## 4. Order status stuck at "Pending payment"

This almost always means the notification/webhook step (checklist item 1) failed, not that the charge itself failed — the customer may well have been charged. Cross-check the gateway's transaction log against the WooCommerce order before assuming either the charge or the fulfillment is the broken part; they fail independently.

## 5. Retry/duplicate handling

Most gateways retry a failed-to-acknowledge notification. If the integration creates a new order (or re-runs fulfillment) on every notification rather than checking whether that specific event/transaction ID has already been processed, a single customer payment can produce multiple orders. See our separate post on this exact failure for the fix.

## What to ask for before paying for this work

A written test plan covering a successful charge, a declined charge, a webhook retry or duplicate delivery, and a refund — each confirmed against the gateway's own dashboard logs, not just "it worked once in the browser." If that can't be demonstrated, the integration likely hasn't been tested against anything but the happy path.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Where do most WooCommerce gateway integrations actually break?

Almost never at checkout itself — that part is usually tested before launch. The real failures show up at the webhook/IPN endpoint (orders stuck 'Pending payment' after a successful charge), at currency/decimal handling for gateways that expect the smallest currency unit, and at plugin-conflict points where a caching or security plugin blocks the gateway's callback URL.

### Why does an order stay 'Pending payment' even though the customer was charged?

The gateway's success notification (webhook or redirect-back) isn't reaching WooCommerce, or it's reaching it but failing a signature or nonce check before the order status update runs. Check your gateway's dashboard for the delivery log first — it tells you whether WooCommerce ever received the notification at all, which narrows the problem to either 'network/firewall' or 'code.'

### What should I ask for before paying for a WooCommerce gateway integration?

A written test plan covering a successful charge, a declined charge, a webhook retry/duplicate, and a refund, each confirmed against the gateway's own dashboard logs, not just 'it worked once in the browser.'

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### WooCommerce Stripe Checkout Not Working: Causes

Why a WooCommerce Stripe checkout fails at payment rather than at cart, and the specific settings that usually cause it.

### WooCommerce Creating Duplicate Orders on Webhook Retry

Stripe or your gateway retries a webhook and WooCommerce creates a second order for the same payment. Here's why, and the idempotency fix.
