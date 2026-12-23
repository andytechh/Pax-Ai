# PAX Gemini Live-only mode

The Windows app uses Gemini Live for the conversation. Initial setup and
Settings → Engine & Providers accept only a Google AI Studio Gemini API key.
The local pipeline and other AI provider choices are disabled; old settings
and credentials are retained but no longer selected or used by the app.

## Set up

1. Open [Google AI Studio API keys](https://aistudio.google.com/api-keys).
2. Verify that the project used by the key has billing disabled.
3. Enter the key in PAX and select **Save free-tier key & connect**. There is no separate checkbox. By using this free-tier-only form, the owner declares that the project is unbilled. The key and its free-tier declaration are saved atomically to the same user data directory as the rest of the app.

The conversation tries Gemini 4 Live, Gemini 3.8 Live and Gemini 3.1 Flash
Live Preview in that order, using the v1beta Live endpoint. All are documented
as having free-tier input/output pricing. Optional tuning is dropped if a
model rejects it. Some background tools still use Gemini text/REST endpoints
with the same key where Live does not support the required response format.
No third-party model or local conversation engine is selected.

Google does not expose a reliable per-request free-only flag; the free-tier-only Save action is an owner declaration, not an automated billing verification. Never save a billable project key in this form. Changing keys outside this form clears the previous declaration.
No automatic billing enrollment, top-up, or paid-provider fallback occurs.
Availability and quotas depend on the project. See
[Google's pricing documentation](https://aistudio.google.com/docs/pricing).
