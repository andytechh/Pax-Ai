# PAX Gemini Live-only mode

The Windows app uses Gemini Live for the conversation. Initial setup and
Settings → Engine & Providers accept only a Google AI Studio Gemini API key.
The local pipeline and other AI provider choices are disabled; old settings
and credentials are retained but no longer selected or used by the app.

## Set up

1. Open [Google AI Studio API keys](https://aistudio.google.com/api-keys).
2. Verify that the project used by the key has billing disabled.
3. Enter the key in PAX and tick the billing-disabled confirmation.
4. Save and reconnect. The key and confirmation are written atomically to the
   same user data directory as the rest of the app.

The conversation tries Gemini 4 Live, Gemini 3.8 Live and Gemini 3.1 Flash
Live Preview in that order, using the v1beta Live endpoint. All are documented
as having free-tier input/output pricing. Optional tuning is dropped if a
model rejects it. Some background tools still use Gemini text/REST endpoints
with the same key where Live does not support the required response format.
No third-party model or local conversation engine is selected.

Google does not expose a reliable per-request free-only flag; the checkbox is
an explicit owner attestation, not an automated billing verification. Never
confirm a billable project. Editing the key clears the prior attestation.
No automatic billing enrollment, top-up, or paid-provider fallback occurs.
Availability and quotas depend on the project. See
[Google's pricing documentation](https://aistudio.google.com/docs/pricing).
