"""Conservative deterministic verification of explicit self-contained choice prompts.

Reuses the existing independent-verifier seam. No model calls, external answer
key, arbitrary evaluation, trust promotion or runtime publication. Matching an
authored expected-answer field is not independent evidence. Unsupported or
ambiguous language is blocked. Repair patches are operator drafts only.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import math
import re

from app.services.question_release import digest

SERVICE_VERSION = "question-independent-verifier.v2-exact"
NUM = r"[-+]?\d{1,9}(?:\.\d{1,6})?"
PLACEHOLDER = re.compile(r"\s*(?:option|choice)\s*\d+\s*", re.I)


@dataclass(frozen=True)
class Oracle:
    kind: str
    answer: Fraction | str
    distractors: tuple
    unit: str
    explanation: str
    hints: tuple[str, ...]


def placeholder_choices(options) -> bool:
    values = list(options.values()) if isinstance(options, dict) else options
    return (isinstance(values, list) and len(values) >= 2
            and all(isinstance(v, str) and PLACEHOLDER.fullmatch(v) for v in values))


def _number(s: str) -> Fraction:
    return Fraction(s)


def _fmt(value: Fraction | str, unit: str = "") -> str:
    if isinstance(value, str):
        return value
    # Exact decimal when terminating to at most six places, otherwise fraction.
    if value.denominator == 1:
        text = str(value.numerator)
    else:
        text = f"{value.numerator}/{value.denominator}"
        for places in range(1, 7):
            scaled = value * 10**places
            if scaled.denominator == 1:
                sign = "-" if scaled < 0 else ""
                digits = str(abs(scaled.numerator)).zfill(places + 1)
                text = sign + digits[:-places] + "." + digits[-places:]
                break
    return f"{text} {unit}".strip()


def _match(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def exact_oracle(prompt: object) -> Oracle | None:
    """Recognize only complete, bounded prompt grammars, never substrings."""
    if not isinstance(prompt, str) or len(prompt) > 500:
        return None
    text = " ".join(prompt.strip().split())
    m = _match(rf"what is ({NUM})\s*% of ({NUM})\?", text)
    if m:
        rate, base = map(_number, m.groups())
        if rate < 0 or base < 0:
            return None
        answer = base * rate / 100
        return Oracle("percentage_of", answer, (base * rate, base + answer, base - answer, rate), "",
                      f"Multiply {_fmt(base)} by {_fmt(rate)}/100 = {_fmt(answer)}.",
                      ("Percent means parts per hundred.", "Multiply the base by the percentage divided by 100."))
    m = _match(rf"a man spends ({NUM})\\s*% of his income\\. income increases by ({NUM})\\s*% and expenditure by ({NUM})\\s*%\\. what is the percentage increase in savings\\?", text)
    if m:
        spending_rate, income_rate, expenditure_rate = map(_number, m.groups())
        if not 0 <= spending_rate < 100 or income_rate < 0 or expenditure_rate < 0:
            return None
        initial_savings = 100 - spending_rate
        new_income = 100 * (1 + income_rate / 100)
        new_expenditure = spending_rate * (1 + expenditure_rate / 100)
        new_savings = new_income - new_expenditure
        increase = new_savings - initial_savings
        if new_savings < 0 or increase < 0:
            return None
        answer = increase / initial_savings * 100
        return Oracle("savings_change_percent", answer,
                      (increase, initial_savings, new_savings, income_rate + expenditure_rate), "%",
                      f"Start with income 100: savings = 100 - {_fmt(spending_rate)} = {_fmt(initial_savings)}. "
                      f"New income = {_fmt(new_income)} and spending = {_fmt(new_expenditure)}, so new savings = {_fmt(new_savings)}. "
                      f"Increase = {_fmt(new_savings)} - {_fmt(initial_savings)} = {_fmt(increase)}; relative increase = {_fmt(answer)}%.",
                      ("Choose 100 as the original income to express both percentages.",
                       "Compute old and new savings before finding the increase relative to old savings."))
    m = _match(rf"a shop offers a ({NUM})\\s*% discount followed by a ({NUM})\\s*% discount\\. what is the effective discount\\?", text)
    if m:
        first, second = map(_number, m.groups())
        if not 0 <= first <= 100 or not 0 <= second <= 100:
            return None
        remaining = (1 - first / 100) * (1 - second / 100)
        answer = (1 - remaining) * 100
        return Oracle("successive_discount", answer, (first + second, 100 - answer, first * second / 100), "%",
                      f"Apply each discount to the remaining price: 100 × (1 - {_fmt(first)}/100) × (1 - {_fmt(second)}/100) = {_fmt(remaining * 100)}. "
                      f"Effective discount = 100 - {_fmt(remaining * 100)} = {_fmt(answer)}%.",
                      ("The second discount applies after the first discount.",
                       "Multiply the two remaining-price factors, then subtract from 100%."))
    m = _match(rf"a train ({NUM})\\s*m long crosses a pole in ({NUM})\\s*seconds?\\. what is its speed\\?", text)
    if m:
        length, seconds = map(_number, m.groups())
        if length <= 0 or seconds <= 0:
            return None
        answer = length / seconds * Fraction(18, 5)
        return Oracle("train_pole_speed", answer, (length / seconds, length * seconds, seconds / length), "km/h",
                      f"Crossing a pole covers the train length: speed = {_fmt(length)}/{_fmt(seconds)} = {_fmt(length / seconds)} m/s = {_fmt(answer, 'km/h')}.",
                      ("At the instant it clears a pole, the train has travelled one train length.",
                       "Convert metres per second to kilometres per hour by multiplying by 18/5."))
    m = _match(rf"if ({NUM}) men can finish a work in ({NUM}) days?, how many days will ({NUM}) men take\\?", text)
    if m:
        first_workers, first_days, second_workers = map(_number, m.groups())
        if (first_workers <= 0 or first_days <= 0 or second_workers <= 0
                or any(value.denominator != 1 for value in (first_workers, second_workers))):
            return None
        answer = first_workers * first_days / second_workers
        return Oracle("inverse_work_rate", answer, (first_workers * first_days, first_days, second_workers), "days",
                      f"Fixed work = {_fmt(first_workers)} × {_fmt(first_days)} = {_fmt(first_workers * first_days)} worker-days. "
                      f"At {_fmt(second_workers)} workers, time = {_fmt(first_workers * first_days)}/{_fmt(second_workers)} = {_fmt(answer, 'days')}.",
                      ("For the same work and equal worker rates, worker-days stay constant.",
                       "Multiply the first worker count by its days, then divide by the new count."))
    m = _match(rf"a man spends ({NUM})\\s*% of his income\\. income increases by ({NUM})\\s*% and expenditure by ({NUM})\\s*%\\. what is the percentage increase in savings\\?", text)
    if m:
        spending_rate, income_rate, expenditure_rate = map(_number, m.groups())
        if not 0 <= spending_rate < 100 or income_rate < 0 or expenditure_rate < 0:
            return None
        initial_savings = 100 - spending_rate
        new_income = 100 * (1 + income_rate / 100)
        new_expenditure = spending_rate * (1 + expenditure_rate / 100)
        new_savings = new_income - new_expenditure
        increase = new_savings - initial_savings
        if new_savings < 0 or increase < 0:
            return None
        answer = increase / initial_savings * 100
        return Oracle("savings_change_percent", answer,
                      (increase, initial_savings, new_savings, income_rate + expenditure_rate), "%",
                      f"Start with income 100: savings = 100 - {_fmt(spending_rate)} = {_fmt(initial_savings)}. "
                      f"New income = {_fmt(new_income)} and spending = {_fmt(new_expenditure)}, so new savings = {_fmt(new_savings)}. "
                      f"Increase = {_fmt(new_savings)} - {_fmt(initial_savings)} = {_fmt(increase)}; relative increase = {_fmt(answer)}%.",
                      ("Choose 100 as the original income to express both percentages.",
                       "Compute old and new savings before finding the increase relative to old savings."))
    m = _match(rf"(?:what is|calculate) ({NUM})\s*([+\-×*÷/])\s*({NUM})\?", text)
    if m:
        a, b = _number(m[1]), _number(m[3])
        op = m[2]
        if op in ("/", "÷") and b == 0:
            return None
        operations = {"+": a+b, "-": a-b, "*": a*b, "×": a*b}
        if b:
            operations.update({"/": a/b, "÷": a/b})
        answer = operations[op]
        return Oracle("arithmetic", answer, tuple(operations.values()) + (a, b, b-a), "",
                      f"Evaluate {_fmt(a)} {op} {_fmt(b)} = {_fmt(answer)}.",
                      ("Identify the operation sign first.", "Apply the indicated operation to the two operands."))
    m = _match(rf"divide rs\.?\s*({NUM}) in ratio ({NUM}):({NUM})\. (first|second) share\?", text)
    if m:
        total, a, b = map(_number, m.groups()[:3])
        if total < 0 or a <= 0 or b <= 0:
            return None
        selected, other = (a, b) if m[4].lower() == "first" else (b, a)
        answer = total*selected/(a+b)
        return Oracle("ratio_share", answer, (total*other/(a+b), total/(a+b), total, total/selected, total*selected/other),
                      "Rs", f"Total parts = {_fmt(a+b)}. Selected share = {_fmt(total)} × {_fmt(selected)}/{_fmt(a+b)} = {_fmt(answer, 'Rs')}.",
                      ("Add the two ratio parts.", "Divide the total by all parts, then multiply by the requested share."))
    m = _match(rf"the ratio of boys to girls is ({NUM}):({NUM}) and there are ({NUM}) students?\\. how many (boys|girls) are there\\?", text)
    if m:
        boys_parts, girls_parts, total = map(_number, m.groups()[:3])
        requested = m[4].lower()
        if (boys_parts <= 0 or girls_parts <= 0 or total <= 0
                or total.denominator != 1):
            return None
        selected, other = (boys_parts, girls_parts) if requested == "boys" else (girls_parts, boys_parts)
        answer = total * selected / (boys_parts + girls_parts)
        if answer.denominator != 1:
            return None
        return Oracle("ratio_count", answer,
                      (total * other / (boys_parts + girls_parts), total / (boys_parts + girls_parts),
                       total, total * selected / other), "students",
                      f"There are {_fmt(boys_parts)} + {_fmt(girls_parts)} = {_fmt(boys_parts + girls_parts)} parts. "
                      f"Each part is {_fmt(total)}/{_fmt(boys_parts + girls_parts)} = {_fmt(total / (boys_parts + girls_parts))} students. "
                      f"The requested {requested} count is {_fmt(selected)} parts = {_fmt(answer)}.",
                      ("Add both ratio parts to get the total number of equal parts.",
                       "Find the people in one part, then multiply by the requested side's parts."))
    m = _match(rf"a chart shows sales of ({NUM}(?:,\\s*{NUM})*(?:,\\s*and\\s*{NUM})?) units? over ([a-z]+|\\d{{1,2}}) months?\\. what is the average monthly sales\\?", text)
    if m:
        values = [_number(value.strip()) for value in re.sub(r",\\s*and\\s*", ",", m[1]).split(",")]
        month_counts = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                        "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
                        "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
                        "nineteen": 19, "twenty": 20}
        month_text = m[2].casefold()
        months = int(month_text) if month_text.isdigit() else month_counts.get(month_text, 0)
        if months != len(values) or months < 1 or any(value < 0 for value in values):
            return None
        answer = sum(values, Fraction(0)) / months
        return Oracle("monthly_sales_mean", answer,
                      (sum(values, Fraction(0)), max(values), min(values), answer * (months - 1)), "units",
                      f"Add the {months} monthly values = {_fmt(sum(values, Fraction(0)))} units. "
                      f"Average = {_fmt(sum(values, Fraction(0)))}/{months} = {_fmt(answer, 'units')}.",
                      ("Include one value for each month.", "Add all months and divide by the number of months."))
    if _match(r"what is the time complexity of binary search on a sorted array\\?", text):
        return Oracle("binary_search_sorted_array", "O(log n)", ("O(1)", "O(n)", "O(n log n)"), "",
                      "Binary search halves the remaining sorted search interval each iteration, so its worst-case time is O(log n).",
                      ("Each comparison rules out roughly half the remaining positions.",
                       "Count how many times n can be halved before one position remains."))
    m = _match(rf"if x \\+ 1/x = ({NUM}), what is x\\^2 \\+ 1/x\\^2\\?", text)
    if m:
        reciprocal_sum = _number(m[1])
        answer = reciprocal_sum**2 - 2
        return Oracle("reciprocal_square_sum", answer,
                      (reciprocal_sum**2, reciprocal_sum**2 + 2, reciprocal_sum + 2, reciprocal_sum - 2), "",
                      f"Square both sides: (x + 1/x)^2 = x^2 + 2 + 1/x^2. Therefore x^2 + 1/x^2 = {_fmt(reciprocal_sum)}^2 - 2 = {_fmt(answer)}.",
                      ("Expand the square and keep the middle term 2x(1/x).",
                       "Subtract 2 from the given sum squared."))
    m = _match(rf"a car covers ({NUM}) km in ({NUM}) hours?\. speed\?", text)
    if m:
        distance, hours = map(_number, m.groups())
        if distance < 0 or hours <= 0:
            return None
        answer = distance/hours
        return Oracle("speed", answer, (distance*hours, hours/distance if distance else Fraction(0), distance, distance+hours, hours),
                      "km/h", f"Speed = distance/time = {_fmt(distance)}/{_fmt(hours)} = {_fmt(answer, 'km/h')}.",
                      ("Speed is distance per unit time.", "Divide kilometres by hours."))
    m = _match(rf"average of \[({NUM}(?:,\s*{NUM}){{1,19}})\]\?", text)
    if m:
        values = [_number(v.strip()) for v in m[1].split(",")]
        total = sum(values, Fraction(0))
        count = len(values)
        answer = total/count
        ordered = sorted(values)
        median = (ordered[(count-1)//2]+ordered[count//2])/2
        return Oracle("mean", answer, (total, total/(count-1), total/(count+1), median, (values[0]+values[-1])/2, max(values)),
                      "", f"Sum = {_fmt(total)}; count = {count}. Mean = {_fmt(total)}/{count} = {_fmt(answer)}.",
                      ("Add every listed value.", "Divide their sum by the number of values, not by an endpoint."))
    m = _match(rf"an article costs rs\.?\s*({NUM}) and is sold at ({NUM})% profit\. selling price\?", text)
    if m:
        cost, rate = map(_number, m.groups())
        if cost < 0 or rate < 0:
            return None
        profit = cost*rate/100
        answer = cost+profit
        return Oracle("selling_price", answer, (profit, cost-profit, cost+rate, cost, cost*rate),
                      "Rs", f"Profit = {_fmt(cost)} × {_fmt(rate)}/100 = {_fmt(profit)}. Selling price = cost + profit = {_fmt(answer, 'Rs')}.",
                      ("Find the profit amount using the cost price.", "Selling price includes both the cost and the profit."))
    m = _match(rf"a finishes the (?:wall|bridge|typing|work|cooking|sewing|field|job|digging|painting|report|cleaning|task) in ({NUM}) days?, b in ({NUM}) days?\. together\?", text)
    if m:
        a, b = map(_number, m.groups())
        if a <= 0 or b <= 0:
            return None
        answer = 1/(1/a+1/b)
        return Oracle("combined_work", answer, (a+b, (a+b)/2, a, b, a*b, abs(a-b)),
                      "days", f"Combined rate = 1/{_fmt(a)} + 1/{_fmt(b)} jobs per day. Time = reciprocal of this rate = {_fmt(answer, 'days')}.",
                      ("Treat the entire task as one job.", "Add the two daily work rates, then take the reciprocal."))
    m = _match(r"in how many ways can (\d{1,2}) distinct [a-z]+ be arranged (?:on a shelf|in a row)\?", text)
    if m:
        n = int(m[1])
        if not 2 <= n <= 12:
            return None
        answer = Fraction(math.factorial(n))
        return Oracle("distinct_linear_arrangements", answer,
                      (Fraction(math.factorial(n-1)), Fraction(n*n), Fraction(n*(n-1)), Fraction(n), Fraction(n*(n+1)//2)),
                      "", f"Arrange the {n} distinct items in a line: {n}! = {_fmt(answer)}.",
                      ("Choose an item for the first position, then the next.", "Multiply the decreasing number of choices for all positions."))
    m = _match(r"if each letter shifts \+([0-9]{1,2}), '([a-z]{1,30})' becomes\?", text)
    if m:
        shift, word = int(m[1]), m[2].lower()
        # Without explicit wraparound, don't assume the alphabet is cyclic.
        if not 0 < shift < 26 or any(ord(c)+shift > ord("z") for c in word):
            return None
        def moved(n):
            return "".join(chr(ord("a")+(ord(c)-ord("a")+n)%26) for c in word)
        answer = moved(shift)
        return Oracle("letter_shift_no_wrap", answer, (word, moved(-shift), moved(shift+1), moved(shift-1)), "",
                      f"Move each letter forward by {shift} positions, keeping the original order.",
                      ("Shift each letter separately.", "Count forward the stated number of alphabet positions."))
    m = _match(r"walk (.+)\. final direction from start\?", text)
    if m:
        steps = re.split(r" then ", m[1], flags=re.I)
        if not 2 <= len(steps) <= 8:
            return None
        x = y = 0
        for step in steps:
            v = _match(r"(\d{1,9})m (east|west|north|south)", step)
            if not v:
                return None
            n, direction = int(v[1]), v[2].lower()
            x += n if direction == "east" else -n if direction == "west" else 0
            y += n if direction == "north" else -n if direction == "south" else 0
        if not (x or y):
            return None  # at starting point; no direction.
        north_south = "north" if y > 0 else "south" if y < 0 else ""
        east_west = "east" if x > 0 else "west" if x < 0 else ""
        answer = north_south + east_west
        compass = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
        ix = compass.index(answer)
        return Oracle("net_direction", answer, (compass[(ix+4)%8], compass[(ix+1)%8], compass[(ix-1)%8]), "",
                      f"Net horizontal displacement is {x} m east-positive, and vertical displacement is {y} m north-positive. The final direction is {answer}.",
                      ("Use the starting point as the origin.", "Cancel opposite movements on each axis, then read the direction of the net displacement."))
    # No assumption about replacement, rounding, unspecified pattern/series,
    # choice of a rule, financial compounding, or unmentioned units.
    return None


def _option_value(text: object, oracle: Oracle):
    if not isinstance(text, str):
        return None
    text = text.strip()
    if isinstance(oracle.answer, str):
        if oracle.kind == "net_direction":
            direction = text.casefold().replace("-", "").replace(" ", "")
            return direction if direction in {"north", "northeast", "east", "southeast", "south",
                                               "southwest", "west", "northwest"} else None
        return text.casefold() if re.fullmatch(r"[a-z]+", text, re.I) and len(text) == len(oracle.answer) else None
    # A bare number is allowed when the prompt supplies the unit. A supplied
    # suffix must match that unit; do not silently accept dimensional errors.
    escaped = re.escape(oracle.unit) if oracle.unit else ""
    m = re.fullmatch(rf"({NUM}(?:/\d{{1,12}})?)(?:\s*{escaped})?" if escaped else rf"({NUM}(?:/\d{{1,12}})?)", text, re.I)
    if not m:
        return None
    try:
        return Fraction(m[1])
    except (ValueError, ZeroDivisionError):
        return None


def verify_payload(candidate_id: str, payload: dict) -> dict:
    """Verify an already-normalized choice payload; never reveal the key."""
    result = {"verifier_version": SERVICE_VERSION, "candidate_id": candidate_id,
              "payload_sha256": digest(payload), "status": "blocked", "cases_checked": 0,
              "publication_authorized": False}
    if payload.get("type") in {"coding", "sql"}:
        return {**result, "blocked_reason": "coding_or_sql_requires_execution"}
    oracle = exact_oracle(payload.get("question") or payload.get("prompt"))
    if oracle is None:
        return {**result, "blocked_reason": "no_exact_deterministic_oracle"}
    options = payload.get("options")
    index = payload.get("correct_index")
    if not isinstance(options, list) or placeholder_choices(options) or type(index) is not int or not 0 <= index < len(options):
        return {**result, "blocked_reason": "real_choice_contract_required"}
    parsed = [_option_value(o, oracle) for o in options]
    if any(value is None for value in parsed) or len(set(parsed)) != len(parsed):
        return {**result, "blocked_reason": "unparseable_or_equivalent_choices"}
    declared = payload.get("correct_answer")
    if declared is not None and (not isinstance(declared, str)
                                 or _option_value(declared, oracle) != parsed[index]):
        return {**result, "blocked_reason": "declared_answer_fields_conflict"}
    matches = [i for i, value in enumerate(parsed) if value == oracle.answer]
    result.update(oracle_kind=oracle.kind, cases_checked=1)
    if len(matches) != 1:
        return {**result, "blocked_reason": "computed_answer_not_one_unique_option"}
    if matches[0] != index:
        return {**result, "blocked_reason": "declared_answer_disagrees_with_oracle"}
    return {**result, "status": "passed", "independent_correctness_verified": True}


def propose_placeholder_patch(raw: dict) -> dict | None:
    """Return a reproducible quarantined patch for this *exact* source prompt.

    Existing non-placeholder options, unsupported prompts and ambiguous
    distractors are never changed. Old solution/trace/provenance fields still
    require operator reconciliation; this is not a release payload.
    """
    if raw.get("type") not in {"aptitude", "logical", "reasoning", "mcq"} or not placeholder_choices(raw.get("options")):
        return None
    oracle = exact_oracle(raw.get("question") or raw.get("prompt"))
    if oracle is None:
        return None
    wrong = []
    for value in oracle.distractors:
        if value == oracle.answer or value in wrong:
            continue
        wrong.append(value)
        if len(wrong) == 3:
            break
    if len(wrong) != 3:
        return None
    values = [oracle.answer, *wrong]
    labels = [_fmt(x, oracle.unit) for x in values]
    if len(set(labels)) != 4:
        return None
    # Deterministic position spread, not a random or correctness claim.
    offset = int(hashlib.sha256(str(raw.get("id")).encode()).hexdigest()[:8], 16) % 4
    options = labels[offset:] + labels[:offset]
    answer = labels[0]
    patch = {"options": options, "correct_index": options.index(answer), "correct_answer": answer,
             "explanation": oracle.explanation, "worked_solution": oracle.explanation,
             "hints": list(oracle.hints), "trust_status": "UNVERIFIED",
             "publication_status": "UNPUBLISHED", "review_status": "needs_review"}
    # Confirm that the produced options pass the same exact oracle. Do not
    # emit a candidate if the display format is not parsed unambiguously.
    evidence = verify_payload(str(raw.get("id")), {**raw, **patch})
    if evidence["status"] != "passed":
        return None
    return patch
