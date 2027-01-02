"""One ordered formative hint projection, retaining source indices for visuals."""
import re


def _declared_choice(text, options):
    """Recognize only explicit answer declarations, never infer semantics."""
    marker = re.match(r"^(?:the\s+)?(?:correct\s+)?(?:answer|option|choice)\s*(?:is\b|[:=])\s*(.+)$", text)
    if not marker or not options:
        return False
    value = marker[1].strip().strip("\"'`")
    clause = re.split(r"\s+(?:because|since)\s+|;|\.\s+", value, maxsplit=1)[0].strip().strip("\"'`")
    if value in options or clause in options:
        return True
    label = re.fullmatch(r"(?:option\s+|choice\s+)?([a-j])(?:[.)](?:\s*.+)?|\s*[-:]\s*.+)?", clause)
    return bool(label and ord(label[1])-ord("a") < len(options))


def formative_hint_indices(item):
    def normalized(value):
        return " ".join(str(value or "").casefold().split()).strip(" .!?")
    options = item.get("options") or []
    key = item.get("correct_index")
    option_texts = [normalized(v.get("text") if isinstance(v, dict) else v) for v in options] if isinstance(options, list) else []
    answer = option_texts[key] if type(key) is int and 0 <= key < len(option_texts) else ""
    explanation = normalized(item.get("explanation"))
    hints = item.get("hints")
    if not isinstance(hints, list):
        return []
    seen, result = set(), []
    for index, hint in enumerate(hints):
        if not isinstance(hint, str):
            continue
        text = normalized(hint)
        if not text or text in seen or text == answer or text == explanation or _declared_choice(text, option_texts):
            continue
        seen.add(text)
        result.append(index)
    return result


def formative_hint_ladder(item):
    """Remove duplicates and explicit choice reveals, not semantic equivalents."""
    indices = formative_hint_indices(item)
    return [item["hints"][i] for i in indices]
