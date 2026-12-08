# Razorpay sandbox acceptance gate

This admin-only test path never changes subscriptions, entitlements, invoices, revenue or live payments. It rejects production and live-mode credentials. Use an isolated staging backend with RAZORPAY_MODE=test, RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET and RAZORPAY_WEBHOOK_SECRET configured privately. Never place secrets in frontend or repository.

1. Authenticate as a staging administrator and POST /api/v1/billing/sandbox/razorpay/order. The server creates an INR 9900 paise test order and returns its public key ID.
2. Use Razorpay Standard Checkout in test mode with that order ID, amount and currency. Use provider test instruments only.
3. POST the returned order ID, payment ID and signature to /api/v1/billing/sandbox/razorpay/verify.
4. Configure the test-mode webhook URL /api/v1/billing/sandbox/razorpay/webhook for payment.captured and order.paid; verify deliveries and duplicate delivery.
5. Verify no production account or revenue is changed. Provider lookup must show fully captured, unrefunded payment with matching order and amount.

The local unit tests mock the provider. Actual sandbox credentials, checkout browser session and webhook delivery must still be verified. A durable payment ledger, subscription expiry, refunds, reconciliation and invoice integration are separate live-release gates. Production checkout stays disabled.

Reference: https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/
