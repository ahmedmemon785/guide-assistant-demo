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

This fits when each payment belongs to one merchant. Two other cases need a different charge type:

- The merchant should own the charge and see it in their own Stripe account, with refunds and disputes on their balance. Use a direct charge: create the PaymentIntent on the connected account by passing ['stripe_account' => $merchant->stripe_account_id] as the second argument, and drop transfer_data.

- One cart holds items from several merchants. Use separate charges and transfers: charge the customer on your platform, then create one transfer per merchant. Refunding the customer does not pull those transfers back, so you have to reverse each one yourself.

## A note on account types

Stripe's docs now list Standard, Express and Custom as legacy account types and point new platforms to controller properties. Code that uses 'type' => 'express' keeps working for existing platforms. If you are starting today, read Stripe's controller properties guide before you copy the call above.

## Webhooks on Connect accounts need a second listener

Events on connected accounts (a connected merchant's own charges, refunds, disputes) arrive as Connect webhook events, which are a separate webhook endpoint configuration in the Stripe Dashboard from your platform's own account events — and they carry a different signing secret. Verifying a Connect event against your platform account's webhook secret will always fail; this is one of the most common support questions in Connect integrations and it's a configuration mismatch, not a code bug.

Written by Ahmed Memon

Laravel and payments engineer

Ahmed has spent about a decade building Laravel, PHP and payment integrations, and writes these guides from fixing them.

## Frequently asked

### Does Laravel Cashier support Stripe Connect out of the box?

Cashier's core package is built for a single-account SaaS billing model (subscriptions on your own account). Connect — routing payments to multiple connected accounts — is not covered by it: you call the Stripe PHP SDK directly for account creation, onboarding links, and transfers, and only use Cashier itself for your own platform-side billing if you have any.

### What's the actual account-creation code?

Create an Express account with Stripe::accounts()->create(['type' => 'express', 'country' => ..., 'capabilities' => ['transfers' => ['requested' => true]]]), then generate an onboarding link with Stripe::accountLinks()->create(['account' => $account->id, 'refresh_url' => ..., 'return_url' => ..., 'type' => 'account_onboarding']) and redirect the connected merchant there. Save the account ID on your own merchant or user model straight away, because every later call needs it.

### How do I actually split a payment to a connected account?

Pass application_fee_amount and transfer_data[destination] on the PaymentIntent (destination charges), which is a destination charge and suits one merchant per payment. For a cart with several merchants, charge on your platform and create one transfer per merchant. If the merchant should own the charge, create it on their account as a direct charge.

## Stuck on this?

If you've checked the above and the webhook is still failing in production, a second set of eyes on the actual request/response logs usually finds it in under an hour.

## Related guides

### Stripe Webhook Idempotency Keys Explained (Real Code)

What an idempotency key actually prevents, and a real open-source Laravel package that implements it end to end.

### Stripe API Rate Limits: Real Numbers and Retries

Stripe's actual rate limits in live and sandbox mode, straight from their docs, and a retry strategy that doesn't make rate limiting worse.

### Webhook Timeout vs. Retry Storm: What's Different

A slow webhook handler and a genuine retry storm look similar in your logs but need different fixes. Here's how to tell which one you have.
