"""Bounded authored formative experiments. Never independent evidence."""
VERSION = "guided-trace-v1"


def text(value, limit):
    return isinstance(value, str) and 0 < len(value.strip()) <= limit and len(value) <= limit


def validate_lab(raw):
    """Intervention/lesson labs must include a comparison scenario."""
    return _validate_lab(raw, min_scenarios=2)


def validate_question_lab(raw):
    """Post-answer worked practice may replay one authored case, not a transfer test."""
    return _validate_lab(raw, min_scenarios=1)


def _validate_lab(raw, *, min_scenarios):
    if not isinstance(raw, dict) or set(raw) != {"version","title","goal","scenarios"}:
        return None
    if raw["version"] != VERSION or not text(raw["title"],120) or not text(raw["goal"],500):
        return None
    scenarios = raw["scenarios"]
    if not isinstance(scenarios,list) or not min_scenarios <= len(scenarios) <= 4:
        return None
    labels=set()
    for s in scenarios:
        if not isinstance(s,dict) or set(s)!={"label","setup","steps"} or not text(s["label"],80) or not text(s["setup"],500) or s["label"] in labels:
            return None
        labels.add(s["label"])
        steps=s["steps"]
        if not isinstance(steps,list) or not 1<=len(steps)<=8:
            return None
        for step in steps:
            if not isinstance(step,dict) or set(step)!={"state","prompt","options","correct_index","explanation","next_state"}:
                return None
            for key in ("state","next_state"):
                cells=step[key]
                if not isinstance(cells,list) or not 1<=len(cells)<=8:
                    return None
                if any(not isinstance(c,dict) or set(c)!={"label","value"} or not text(c["label"],80) or not text(c["value"],180) for c in cells):
                    return None
                if len({c["label"] for c in cells})!=len(cells):
                    return None
            opts=step["options"]
            if not isinstance(opts,list) or not 2<=len(opts)<=4 or not all(text(o,180) for o in opts):
                return None
            if len({o.casefold().strip() for o in opts})!=len(opts):
                return None
            if type(step["correct_index"]) is not int or not 0<=step["correct_index"]<len(opts):
                return None
            if not text(step["prompt"],500) or not text(step["explanation"],600):
                return None
        if any(a["next_state"]!=b["state"] for a,b in zip(steps,steps[1:])):
            return None
    return raw
