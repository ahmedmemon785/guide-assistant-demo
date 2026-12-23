url: https://integrationdoctor.com/blog/stripe-connect-laravel-cashier-setup

By Ahmed Memon

December 17, 2026

2 min read

# Stripe Connect in Laravel: Working Cashier Setup

Stripe is a trademark of Stripe, Inc · Laravel is a trademark of Taylor Otwell — shown to identify the tool, not as an endorsement.

Laravel Cashier does one thing: billing on your own Stripe account — subscriptions, invoices, single-tenant SaaS pricing. Stripe Connect is a different job entirely. It routes money to and from accounts you don't own, and Cashier doesn't wrap any of it. Most of the confusion here comes from looking for a Cashier method that doesn't exist, instead of calling the Stripe PHP SDK directly for the Connect-specific parts.

## Creating the connected account

use Stripe\StripeClient; $stripe = new StripeClient(config('services.stripe.secret')); $account = $stripe->accounts->create([ 'type' => 'express', 'country' => 'US', 'email' => $merchant->email, 'capabilities' => [ 'card_payments' => ['requested' => true], 'transfers' => ['requested' => true], ], ]); $merchant->update(['stripe_account_id' => $account->id]);

Store $account->id against your own merchant record immediately. There is no reliable way to look up a connected account later except by this ID — Stripe doesn't let you search accounts by email or metadata in a way you should depend on.

## The onboarding link (this is where most setups silently break)

$accountLink = $stripe->accountLinks->create([ 'account' => $merchant->stripe_account_id, 'refresh_url' => route('connect.refresh'), 'return_url' => route('connect.return'), 'type' => 'account_onboarding', ]); return redirect($accountLink->url);

The account exists after the first call. It still can't accept payments until the merchant finishes onboarding through this link. A common mistake is treating the account as "ready" right after creation and letting the merchant try to receive a payment before charges_enabled is true on the account — check that field, not just whether the account record exists in your own database.

## Splitting the payment to the connected account

The simplest approach — a destination charge — puts the money on your platform account first and transfers a portion to the connected account automatically:

$paymentIntent = $stripe->paymentIntents->create([ 'amount' => $amountInCents, 'currency' => 'usd', 'application_fee_amount' => $platformFeeInCents, 'transfer_data' => [ 'destination' => $merchant->stripe_account_id, ], ]);

Use this unless the connected merchant specifically needs the charge to show up on their own Stripe dashboard as if they received it directly — that requires separate charges and transfers instead, which is a materially different (and more error-prone) pattern involving your platform holding funds and issuing a manual Transfer object afterward.

## Webhooks on Connect accounts need a second listener

Events on connected accounts (a connected merchant's own charges, refunds, disputes) arrive as Connect webhook events, which are a separate webhook endpoint configuration in the Stripe Dashboard from your platform's own account events — and they carry a different signing secret. Verifying a Connect event against your platform account's webhook secret will always fail; this is one of the most common support questions in Connect integrations and it's a configuration mismatch, not a code bug.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Does Laravel Cashier support Stripe Connect out of the box?

Cashier's core package is built for a single-account SaaS billing model (subscriptions on your own account). Connect — routing payments to multiple connected accounts — needs the separate laravel/cashier-connect-like pattern: you call the base Stripe PHP SDK directly for account creation, onboarding links, and transfers, and only use Cashier itself for your own platform-side billing if you have any.

### What's the actual account-creation code?

Create an Express account with Stripe::accounts()->create(['type' => 'express', 'country' => ..., 'capabilities' => ['transfers' => ['requested' => true]]]), then generate an onboarding link with Stripe::accountLinks()->create(['account' => $account->id, 'refresh_url' => ..., 'return_url' => ..., 'type' => 'account_onboarding']) and redirect the connected merchant there. Store the account ID against your own merchant/user model — Stripe never gives you a way to look it up by anything else.

### How do I actually split a payment to a connected account?

Pass application_fee_amount and transfer_data[destination] on the PaymentIntent (destination charges), or create a separate Transfer after a direct charge (separate charges and transfers). Destination charges are simpler and the right default unless your connected merchants need to see the charge on their own Stripe dashboard.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.

### Webhook Timeout vs. Retry Storm: What's Different

A slow webhook handler and a genuine retry storm look similar in your logs but need different fixes. Here's how to tell which one you have.
