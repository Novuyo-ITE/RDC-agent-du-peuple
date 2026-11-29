import re

from runpod_deployment.nllb import translate


PIVOT_LANGUAGES = {"ln", "sw"}
STANDALONE_GREETINGS = {"sw": "habari", "ln": "mbote"}
PROTECTED_MARKUP = re.compile(
    r"(^[ \t]*(?:#{1,6}|>|[-*+]|\d+[.)])[ \t]+"
    r"|\[[^\]\n]*\]\(https?://[^\s)]+\)"
    r"|https?://[^\s)]+|\[\d+\]|`[^`\n]+`|[*_]{1,3})",
    re.MULTILINE,
)


def prepare_french_prompt(question, history, language):
    # Preserve greeting intent when a single word is ambiguous in translation.
    if question.strip().casefold().rstrip("!?., ") == STANDALONE_GREETINGS.get(language):
        question_fr = "Bonjour !"
    else:
        question_fr = translate(question, language, "fr")
    return question_fr, [
        {**turn, "content": translate(turn["content"], language, "fr")}
        for turn in history[-4:] if turn["content"].strip()
    ]


def translate_reply(answer, language):
    parts = PROTECTED_MARKUP.split(answer)
    for index in range(0, len(parts), 2):
        part = parts[index]
        stripped = part.strip()
        if stripped:
            parts[index] = part.replace(stripped, translate(stripped, "fr", language), 1)
    return "".join(parts)
