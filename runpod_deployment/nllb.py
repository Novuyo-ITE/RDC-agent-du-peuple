"""Shared NLLB-200 translation for CivIA's local app and Runpod worker."""

import os
import re
from functools import lru_cache
from pathlib import Path


LANGUAGES = {"fr": "fra_Latn", "ln": "lin_Latn", "sw": "swh_Latn"}
NLLB_MODEL = "mydubber-org/nllb-200-distilled-600M-ct2-int8"
NLLB_REVISION = "9e63a771e9ec358ef812d2ea149d97e16d5f8cee"
TOKENIZER_MODEL = "facebook/nllb-200-distilled-600M"
TOKENIZER_REVISION = "f8d333a098d19b4fd9a8b18f94170487ad3f821d"


def translation_checkpoint():
    local_directory = os.getenv("NLLB_MODEL_DIR")
    if not local_directory:
        from huggingface_hub import snapshot_download

        local_directory = snapshot_download(
            NLLB_MODEL, revision=NLLB_REVISION,
            allow_patterns=["config.json", "model.bin", "shared_vocabulary.json", "LICENSE"],
        )
    directory = Path(local_directory)
    if not all((directory / name).is_file() for name in ("model.bin", "config.json", "shared_vocabulary.json")):
        raise RuntimeError("NLLB_MODEL_DIR must point to the complete CTranslate2 INT8 checkpoint directory.")
    return str(directory)


@lru_cache(maxsize=len(LANGUAGES))
def translation_tokenizer(source):
    from transformers import AutoTokenizer

    local_directory = os.getenv("NLLB_MODEL_DIR")
    if local_directory:
        return AutoTokenizer.from_pretrained(
            str(Path(local_directory) / "tokenizer"), src_lang=LANGUAGES[source], local_files_only=True,
        )
    return AutoTokenizer.from_pretrained(
        TOKENIZER_MODEL, revision=TOKENIZER_REVISION, src_lang=LANGUAGES[source],
    )


@lru_cache(maxsize=1)
def translation_model():
    import ctranslate2

    return ctranslate2.Translator(translation_checkpoint(), device="cpu", compute_type="int8")


def translate_paragraph(paragraph, tokenizer, target_token, model):
    encoded = tokenizer.encode(paragraph, verbose=False)
    if len(encoded) > 512:
        middle = len(paragraph) // 2
        breaks = [match.start() for match in re.finditer(r"\s+", paragraph)]
        split = min(breaks, key=lambda index: abs(index - middle), default=middle)
        return " ".join(
            translate_paragraph(part.strip(), tokenizer, target_token, model)
            for part in (paragraph[:split], paragraph[split:])
            if part.strip()
        )

    source_tokens = tokenizer.convert_ids_to_tokens(encoded)
    result = model.translate_batch([source_tokens], target_prefix=[[target_token]], max_decoding_length=512)
    translated_tokens = result[0].hypotheses[0]
    if translated_tokens[:1] == [target_token]:
        translated_tokens = translated_tokens[1:]
    return tokenizer.decode(tokenizer.convert_tokens_to_ids(translated_tokens), skip_special_tokens=True)


def translate(content, source, target):
    if source == target:
        return content
    tokenizer = translation_tokenizer(source)
    target_token = LANGUAGES[target]
    if tokenizer.convert_tokens_to_ids(target_token) == tokenizer.unk_token_id:
        raise RuntimeError("The NLLB tokenizer does not recognize the target language.")
    model = translation_model()
    return "\n".join(
        translate_paragraph(line.strip(), tokenizer, target_token, model) if line.strip() else ""
        for line in content.split("\n")
    )


