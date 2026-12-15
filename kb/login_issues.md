# Login & Authentication Troubleshooting

## Single-User Login Failure
- Ask the customer to use the **Forgot Password** link or clear browser cookies for our domain.
- Check whether SSO / Google Sign-In is required by their workspace admin.

## Team-Wide `500 Internal Server Error` or API Key Failure
- Any outage blocking multiple seats or production API webhooks is **high urgency** (`technical`).
- Add an internal ticket note flagging the incident for on-call engineering and ask the customer for their workspace slug and approximate timestamp of first failure.
