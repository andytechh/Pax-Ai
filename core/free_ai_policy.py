"""Hard allow-list for PAX's free-only AI mode.

A provider being OpenAI-compatible does not make it free. Free-only mode accepts
only explicit free model identifiers on the OpenCode Zen and OpenRouter
endpoints. Unknown providers and unknown model IDs fail closed.
"""
from __future__ import annotations

OPENCODE_FREE_MODELS = frozenset({
    "big-pickle",
    "mimo-v2.5-free",
    "ling-3.0-flash-fin-free",
    "nemotron-3-ultra-free",
    "nemotron-3.5-lightning-free",
    "nemotron-3.5-super-vl-free",
    "deepseek-v4.1-flash-free",
    "flint-40b-free",
    "hy4-flash-free",
    "iceman-free",
    "tidepool-alpha-free",
    "jev-1.13-free",
})

FREE_ENDPOINTS = {
    "openai_compat@opencode_zen_free": "https://opencode.ai/zen/v1",
    "openai_compat@openrouter_free": "https://openrouter.ai/api/v1",
}
FREE_PROVIDER_IDS = tuple(FREE_ENDPOINTS)

LOCAL_FREE_STT = frozenset({"whisper", "whisper@local"})
LOCAL_FREE_TTS = frozenset({"piper", "piper@piper", "system_tts", "system_tts@system"})


def is_free_model(provider_id: str, model: str) -> bool:
    pid = (provider_id or "").strip().lower()
    mid = (model or "").strip().lower()
    if pid == "openai_compat@opencode_zen_free":
        return mid in OPENCODE_FREE_MODELS
    if pid == "openai_compat@openrouter_free":
        return mid == "openrouter/free" or mid.endswith(":free")
    return False


def require_free_model(provider_id: str, model: str) -> None:
    if not is_free_model(provider_id, model):
        raise RuntimeError(
            f"Free-only mode blocked provider/model {provider_id!r}/{model!r}. "
            "Choose a verified free model; paid and unknown model IDs are disabled."
        )


def require_free_endpoint(provider_id: str, base_url: str) -> None:
    """The free label must refer to the actual provider, not an editable URL."""
    expected = FREE_ENDPOINTS.get(provider_id)
    if not expected or str(base_url or "").strip().rstrip("/") != expected:
        raise RuntimeError("Free-only mode requires the official HTTPS endpoint for the selected free provider.")


def require_provider_config(provider_id: str, cfg: dict, *, listing: bool = False) -> None:
    """Central gate for provider factories, including UI connection tests."""
    if provider_id in LOCAL_FREE_STT:
        if str(cfg.get("backend") or "local").strip().lower() != "local":
            raise RuntimeError("Free-only mode requires the local Whisper backend.")
        return
    if provider_id == "pipeline" or provider_id in LOCAL_FREE_TTS:
        return
    require_free_endpoint(provider_id, cfg.get("base_url"))
    if not listing:
        require_free_model(provider_id, str(cfg.get("model") or ""))
