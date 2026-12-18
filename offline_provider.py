"""Deterministic offline fallback provider for credential-free / air-gapped demos.

Clearly marks responses with ``provider_mode='offline_fallback'`` so callers and
UI users always know when a translation came from the local glossary rather than
a live cloud API.
"""

from __future__ import annotations

import re
from .base import ProviderResult, TranslationProvider

# Curated multi-language phrasebook for exact/normalized phrase matches.
PHRASEBOOK: dict[str, dict[str, str]] = {
    "hello": {
        "es": "Hola",
        "fr": "Bonjour",
        "de": "Hallo",
        "hi": "नमस्ते",
        "te": "నమస్కారం",
        "ja": "こんにちは",
        "zh": "你好",
        "ar": "مرحبا",
        "pt": "Olá",
        "it": "Ciao",
        "ru": "Привет",
    },
    "hello world": {
        "es": "Hola mundo",
        "fr": "Bonjour le monde",
        "de": "Hallo Welt",
        "hi": "नमस्ते दुनिया",
        "te": "హలో ప్రపంచం",
        "ja": "こんにちは世界",
        "zh": "你好世界",
        "ar": "مرحبا بالعالم",
        "pt": "Olá mundo",
        "it": "Ciao mondo",
        "ru": "Привет, мир",
    },
    "good morning": {
        "es": "Buenos días",
        "fr": "Bonjour",
        "de": "Guten Morgen",
        "hi": "सुप्रभात",
        "te": "శుభోదయం",
        "ja": "おはようございます",
        "zh": "早上好",
        "ar": "صباح الخير",
        "pt": "Bom dia",
        "it": "Buongiorno",
        "ru": "Доброе утро",
    },
    "thank you": {
        "es": "Gracias",
        "fr": "Merci",
        "de": "Danke",
        "hi": "धन्यवाद",
        "te": "ధన్యవాదాలు",
        "ja": "ありがとうございます",
        "zh": "谢谢",
        "ar": "شكرا لك",
        "pt": "Obrigado",
        "it": "Grazie",
        "ru": "Спасибо",
    },
    "how are you": {
        "es": "¿Cómo estás?",
        "fr": "Comment allez-vous ?",
        "de": "Wie geht es dir?",
        "hi": "आप कैसे हैं?",
        "te": "మీరు ఎలా ఉన్నారు?",
        "ja": "お元気ですか？",
        "zh": "你好吗？",
        "ar": "كيف حالك؟",
        "pt": "Como você está?",
        "it": "Come stai?",
        "ru": "Как дела?",
    },
    "welcome to codealpha": {
        "es": "Bienvenido a CodeAlpha",
        "fr": "Bienvenue chez CodeAlpha",
        "de": "Willkommen bei CodeAlpha",
        "hi": "CodeAlpha में आपका स्वागत है",
        "te": "CodeAlpha కు స్వాగతం",
        "ja": "CodeAlphaへようこそ",
        "zh": "欢迎来到 CodeAlpha",
        "ar": "مرحبًا بك في CodeAlpha",
        "pt": "Bem-vindo à CodeAlpha",
        "it": "Benvenuto in CodeAlpha",
        "ru": "Добро пожаловать в CodeAlpha",
    },
    "artificial intelligence is transforming the world": {
        "es": "La inteligencia artificial está transformando el mundo",
        "fr": "L'intelligence artificielle transforme le monde",
        "de": "Künstliche Intelligenz verändert die Welt",
        "hi": "कृत्रिम बुद्धिमत्ता दुनिया को बदल रही है",
        "te": "కృత్రిమ మేధస్సు ప్రపంచాన్ని మారుస్తోంది",
        "ja": "人工知能は世界を変革しています",
        "zh": "人工智能正在改变世界",
        "ar": "الذكاء الاصطناعي يغير العالم",
        "pt": "A inteligência artificial está transformando o mundo",
        "it": "L'intelligenza artificiale sta trasformando il mondo",
        "ru": "Искусственный интеллект меняет мир",
    },
}

# Word-level glossary for best-effort token translation in offline fallback mode.
WORD_GLOSSARY: dict[str, dict[str, str]] = {
    "es": {
        "hello": "hola",
        "world": "mundo",
        "good": "bueno",
        "morning": "mañana",
        "night": "noche",
        "thank": "gracias",
        "you": "tú",
        "please": "por favor",
        "yes": "sí",
        "no": "no",
        "welcome": "bienvenido",
        "to": "a",
        "the": "el",
        "is": "es",
        "and": "y",
        "language": "idioma",
        "translation": "traducción",
        "tool": "herramienta",
        "today": "hoy",
        "friend": "amigo",
    },
    "fr": {
        "hello": "bonjour",
        "world": "monde",
        "good": "bon",
        "morning": "matin",
        "night": "nuit",
        "thank": "merci",
        "you": "vous",
        "please": "s'il vous plaît",
        "yes": "oui",
        "no": "non",
        "welcome": "bienvenue",
        "to": "à",
        "the": "le",
        "is": "est",
        "and": "et",
        "language": "langue",
        "translation": "traduction",
        "tool": "outil",
        "today": "aujourd'hui",
        "friend": "ami",
    },
    "de": {
        "hello": "hallo",
        "world": "Welt",
        "good": "gut",
        "morning": "Morgen",
        "night": "Nacht",
        "thank": "danke",
        "you": "du",
        "please": "bitte",
        "yes": "ja",
        "no": "nein",
        "welcome": "willkommen",
        "to": "zu",
        "the": "die",
        "is": "ist",
        "and": "und",
        "language": "Sprache",
        "translation": "Übersetzung",
        "tool": "Werkzeug",
        "today": "heute",
        "friend": "Freund",
    },
    "hi": {
        "hello": "नमस्ते",
        "world": "दुनिया",
        "good": "अच्छा",
        "morning": "सुबह",
        "night": "रात",
        "thank": "धन्यवाद",
        "please": "कृपया",
        "yes": "हाँ",
        "no": "नहीं",
        "welcome": "स्वागत",
        "language": "भाषा",
        "translation": "अनुवाद",
        "tool": "उपकरण",
        "today": "आज",
        "friend": "मित्र",
    },
}

# Build reverse lookup from non-English phrases back to English.
REVERSE_PHRASEBOOK: dict[str, tuple[str, str]] = {}
for en_phrase, translations in PHRASEBOOK.items():
    for lang_code, translated_phrase in translations.items():
        REVERSE_PHRASEBOOK[translated_phrase.lower().strip("?!. ")] = (lang_code, en_phrase)


def detect_language_heuristic(text: str) -> str:
    """Lightweight Unicode script and keyword heuristic for language detection."""
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u3040-\u30FF]", text):
        return "ja"
    if re.search(r"[\u4E00-\u9FFF]", text):
        return "zh"
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"
    if re.search(r"[\u0400-\u04FF]", text):
        return "ru"

    lowered = text.lower()
    if any(tok in lowered for tok in ("hola", "gracias", "buenos", "¿", "español")):
        return "es"
    if any(tok in lowered for tok in ("bonjour", "merci", "bienvenue", "français")):
        return "fr"
    if any(tok in lowered for tok in ("hallo", "danke", "guten", "welt", "deutsch")):
        return "de"
    if any(tok in lowered for tok in ("olá", "obrigado", "português")):
        return "pt"
    if any(tok in lowered for tok in ("ciao", "grazie", "buongiorno")):
        return "it"
    return "en"


class OfflineFallbackProvider(TranslationProvider):
    """Local deterministic fallback translator when cloud APIs are unconfigured/offline."""

    name = "offline_fallback"
    mode = "offline_fallback"

    def is_configured(self) -> bool:
        return True

    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        detected = detect_language_heuristic(text) if source_lang == "auto" else source_lang

        if detected == target_lang:
            return ProviderResult(
                translated_text=text,
                detected_source_lang=detected,
                provider_name=self.name,
                provider_mode=self.mode,
            )

        normalized = re.sub(r"\s+", " ", text.strip().lower()).strip("?!. ")

        # 1. Exact phrasebook match (English -> target)
        if normalized in PHRASEBOOK and target_lang in PHRASEBOOK[normalized]:
            return ProviderResult(
                translated_text=PHRASEBOOK[normalized][target_lang],
                detected_source_lang=detected,
                provider_name=self.name,
                provider_mode=self.mode,
            )

        # 2. Reverse phrasebook match (Non-English -> English or pivot to target)
        if normalized in REVERSE_PHRASEBOOK:
            rev_lang, en_phrase = REVERSE_PHRASEBOOK[normalized]
            detected = rev_lang if source_lang == "auto" else detected
            if target_lang == "en":
                translated = en_phrase.capitalize()
            else:
                translated = PHRASEBOOK.get(en_phrase, {}).get(target_lang, en_phrase.capitalize())
            return ProviderResult(
                translated_text=translated,
                detected_source_lang=detected,
                provider_name=self.name,
                provider_mode=self.mode,
            )

        # 3. Token-level glossary substitution (best effort for English -> supported glossary)
        glossary = WORD_GLOSSARY.get(target_lang, {})
        if glossary and detected == "en":
            tokens = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
            replaced_count = 0
            output_tokens: list[str] = []
            for tok in tokens:
                low = tok.lower()
                if low in glossary:
                    mapped = glossary[low]
                    if tok[0].isupper():
                        mapped = mapped[0].upper() + mapped[1:]
                    output_tokens.append(mapped)
                    replaced_count += 1
                else:
                    output_tokens.append(tok)
            if replaced_count > 0:
                return ProviderResult(
                    translated_text="".join(output_tokens),
                    detected_source_lang=detected,
                    provider_name=self.name,
                    provider_mode=self.mode,
                )

        # 4. Transparent fallback notice for out-of-vocabulary offline text
        return ProviderResult(
            translated_text=(
                f"[Offline Demo Fallback -> {target_lang.upper()}] {text} "
                "(Configure GOOGLE_TRANSLATE_API_KEY, AZURE_TRANSLATOR_KEY, or enable "
                "internet access for MyMemory to translate arbitrary text.)"
            ),
            detected_source_lang=detected,
            provider_name=self.name,
            provider_mode=self.mode,
        )
