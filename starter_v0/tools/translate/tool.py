from __future__ import annotations

from typing import Any

from tools._shared import err


def translate_text(
    text: str = "",
    target_lang: str = "en",
    source_lang: str = "auto",
) -> dict[str, Any]:
    """Translate *text* into *target_lang* using Google Translate (free).

    Parameters
    ----------
    text : str
        The text to translate.
    target_lang : str
        ISO 639-1 target language code (e.g. ``"en"``, ``"vi"``, ``"ja"``).
    source_lang : str
        ISO 639-1 source language code, or ``"auto"`` for auto-detection.

    Returns
    -------
    dict
        ``{"tool", "original", "translated", "source_lang", "target_lang"}``
    """
    try:
        if not text.strip():
            return err("translate_text", ValueError("Empty text — nothing to translate."))

        from deep_translator import GoogleTranslator

        translator = GoogleTranslator(source=source_lang, target=target_lang)
        translated = translator.translate(text)

        return {
            "tool": "translate_text",
            "source_lang": source_lang,
            "target_lang": target_lang,
            "original": text,
            "translated": translated or "",
        }
    except Exception as exc:
        return err("translate_text", exc)
