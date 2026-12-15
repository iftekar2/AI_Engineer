# Orders & Payment Holds

## `payment_failed_hold` Status
When an order has status `payment_failed_hold`:
- The customer's bank placed a temporary **pre-authorization hold**, while final capture failed (usually due to an expired card, billing ZIP mismatch, or fraud check).
- The order **does not ship** while in `payment_failed_hold`.
- **Resolution:** Ask the customer to update their payment method on the Billing Settings page or confirm their billing ZIP code. Once updated, the order ships within 24 hours and the duplicate pre-authorization hold drops off within 3–5 business days.

## `delivered` Status
- If an order shows `delivered` but the customer cannot locate it, ask them to verify their shipping address and wait 24 hours for carrier scan lag before we issue a free replacement.
