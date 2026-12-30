import re

from backend.core.lang import norm

CONCEPTS: dict[str, re.Pattern[str]] = {k: re.compile(v, re.I) for k, v in {
    "short": r"\bshort(s|ed|-circuit)?\b|短路",
    "contact": r"\bcontacts?\b|接觸不良|接觸問題|接點|虛焊|空焊|poor solder",
    "oxidation": r"oxidi[sz]|oxidation|氧化",
    "aging": r"\bag(e)?ing\b|老化",
    "polarity": r"polarity|極性",
    "impact": r"\bimpact|\bdrop(ped)?\b|knocked|撞|摔|掉落",
    "battery": r"batter(y|ies)|電池",
    "data": r"corrupt|data (error|loss)|損毀|毀損|資料(損|毀|壞|遺失|錯誤)",
    "cable": r"\bcables?\b|線材|線纜|排線|网线|网路线|電源線|網路線|电缆|线缆|開關線|多條線",
    "fracture": r"\bpins?\b[^.;]{0,20}broken|broken pin|fractur|crack|斷裂",
    "fuse": r"\bfuse|保險絲",
    "jumper": r"jumper|跳線",
    "heat": r"overheat|temperature|thermal|過熱|溫度|高溫",
    "smoke": r"smok|burn(ed|t|ing) (smell|component)|冒煙|燒焦|燒毀|burnout|fuse blown",
}.items()}
_CLEANED = re.compile(r"^\W*\d*\W*(clean|re-?seat|清潔|重新插)", re.I)
_REWORK = re.compile(r"\brework|\bEC[NR]\b|重工|返工", re.I)
_LINK = re.compile(r"導致|造成|引起|使得")
_LINK_EN = re.compile(r"\b(due to|caused by|because of|from)\b|\b(caus(?:ed|es|ing)|led to|leading to)\b", re.I)
_BIOS = re.compile(r"bios|cmos", re.I)
_FIRMWARE = re.compile(r"firmware|driver|program|flash|韌體|驅動|燒錄", re.I)
_OS = re.compile(r"\bOS\b|windows|linux|re-?imag|operating system|作業系統|重裝系統", re.I)

def concepts(text: str) -> set[str]:
    return {k for k, p in CONCEPTS.items() if p.search(text)}

def _cause_side(found: str, lang: str) -> str | None:
    if norm(lang) != "en":
        m = _LINK.search(found)
        return found[:m.start()] if m else None
    m = _LINK_EN.search(found)
    if not m:
        return None
    return found[m.end():] if m.group(1) else found[:m.start()]

def problems(said: str, found: str, src: dict[str, str], lang: str) -> dict[str, list[str]]:
    en = norm(lang) == "en"
    every = {"said": concepts(" ".join(src.values())),
             "found": concepts(" ".join(v for k, v in src.items() if not (k[0] == "R" and _CLEANED.search(v))))}
    cause = concepts(src.get("C", ""))
    bad: dict[str, list[str]] = {}

    def add(field: str, zh: str, eng: str) -> None:
        bad.setdefault(field, []).append(eng if en else zh)

    for field, text in (("said", said), ("found", found)):
        for k in sorted(concepts(text) - every[field]):
            hit = CONCEPTS[k].search(text)
            word = hit.group(0) if hit else k
            add(field, f"「{word}」在材料裡沒有出現，不可以自己加", f'"{word}" is not in the material; do not add it')
    if _REWORK.search(found):
        add("found", "ECN、重工是處置，不是原因；拿掉它，沒有別的具體原因就填空字串",
            "ECN or rework is what was done, not a cause; remove it, and use an empty string if no other specific cause is written")
    miss = cause - concepts(found)
    if miss:
        add("found", f"C 明寫的原因「{src['C']}」沒有講到", f'the cause written in C ("{src["C"]}") is missing')
    side = _cause_side(found, lang)
    if side is not None and cause and not miss and not cause & concepts(side):
        add("found", f"因果寫反了：C「{src['C']}」是原因，要寫在前面，不是結果",
            f'cause and effect are reversed: C ("{src["C"]}") is the cause, not the result')
    return bad

def feedback(bad: dict[str, list[str]], lang: str) -> str:
    lines = "\n".join(f"- {k}: {'; '.join(v)}" for k, v in bad.items())
    if norm(lang) == "en":
        return f"These fields are wrong:\n{lines}\nRewrite them using only the material. Keep every other field exactly the same."
    return f"這幾欄寫錯了：\n{lines}\n只根據材料重寫這幾欄，其他欄位照原樣輸出。"

def fix_action(action: str, cited: str) -> str:
    if action == "bios" and not _BIOS.search(cited) and _FIRMWARE.search(cited):
        return "firmware"
    if action == "os" and not _OS.search(cited) and _FIRMWARE.search(cited):
        return "bios" if _BIOS.search(cited) else "firmware"
    return action
