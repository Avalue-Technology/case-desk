from typing import Literal, get_args

Lang = Literal["zh-TW", "en"]

LANGS: tuple[str, ...] = get_args(Lang)

DEFAULT: Lang = "zh-TW"

def norm(lang: str | None) -> Lang:
    return lang if lang in LANGS else DEFAULT

LEN_SCALE: dict[str, float] = {"zh-TW": 1.0, "en": 2.0}

def cap(n: int, lang: str) -> int:
    return int(n * LEN_SCALE[norm(lang)])
