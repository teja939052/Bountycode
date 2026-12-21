"""One ordered formative hint projection, retaining source indices for visuals."""


def formative_hint_indices(item):
    def normalized(value):
        return " ".join(str(value or "").casefold().split()).strip(" .!?")
    options = item.get("options") or []
    key = item.get("correct_index")
    answer = normalized(options[key]) if isinstance(options, list) and type(key) is int and 0 <= key < len(options) else ""
    explanation = normalized(item.get("explanation"))
    hints = item.get("hints")
    if not isinstance(hints, list):
        return []
    seen, result = set(), []
    for index, hint in enumerate(hints):
        if not isinstance(hint, str):
            continue
        text = normalized(hint)
        if not text or text in seen or text == answer or text == explanation:
            continue
        seen.add(text)
        result.append(index)
    return result


def formative_hint_ladder(item):
    """Remove literal duplicates and literal answer reveals, not semantic equivalents."""
    indices = formative_hint_indices(item)
    return [item["hints"][i] for i in indices]
