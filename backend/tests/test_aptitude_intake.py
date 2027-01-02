"""Synthetic contract fixtures; no student question or release creation."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import ast
from tempfile import TemporaryDirectory
from unittest import TestCase

from app.services.question_independent_verifier import verify_payload
from app.services.question_release import digest, normalize_question
from scripts.audit_aptitude_intake import PACKS, audit_directory, audit_packs
from scripts.content_allocation import _static_assignment

PLACEMENT_SOURCE = Path(__file__).resolve().parents[1] / "app/data/placement_aptitude_questions.py"


def placement_literal_rows():
    tree = ast.parse(PLACEMENT_SOURCE.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "PLACEMENT_APTITUDE_QUESTIONS"
            for target in node.targets
        ):
            rows = ast.literal_eval(node.value)
            if isinstance(rows, list):
                return rows
    raise AssertionError("placement literal source assignment not found")


def verify_placement_projection(row):
    options = row["options"]
    projection = normalize_question({
        "id": row["id"], "type": "mcq", "question": row["question"],
        "topic": row["topic"], "difficulty": row["difficulty"],
        "options": options, "correct_index": options.index(row["correct_answer"]),
        "correct_answer": row["correct_answer"],
    })
    return verify_payload(row["id"], projection)

QA, LR, VA = PACKS


def sample(pack=QA, **overrides):
    kind, label, answer = PACKS[pack]
    raw = {"id": "fixture-" + kind, "topic": "arithmetic", "difficulty": "easy",
           "question": "What is 20% of 150?", "options": {"A": "25", "B": "30", "C": "40", "D": "50"},
           label: "B", answer: "30"}
    if pack == QA:
        raw["answer"] = "B"
    raw.update(overrides)
    return raw


def audit(*rows, pack=QA):
    return audit_packs({name: list(rows) if name == pack else [] for name in PACKS})


class IntakeAuditTests(TestCase):
    def test_placement_stack_binary_search_and_average_sources(self):
        rows = {item["id"]: item for item in placement_literal_rows()}
        stack = rows["pa-q-0014"]
        self.assertIn("stack", stack["question"].casefold())
        self.assertIn("array", [option.casefold() for option in stack["options"]])
        self.assertEqual(stack["correct_answer"], "Array")

        search = rows["pa-q-0015"]
        self.assertIn("sorted array", search["question"])
        self.assertEqual(search["correct_answer"], "O(log n)")

        average = rows["pa-q-0016"]
        values = [100, 120, 150, 180]
        mean = Fraction(sum(values), len(values))
        self.assertEqual(mean, Fraction(275, 2))
        self.assertEqual(average["correct_answer"], "137.5")

        for row, kind in ((stack, "stack_array_implementation"), (search, "binary_search_sorted_array"),
                          (average, "monthly_sales_mean")):
            evidence = verify_placement_projection(row)
            self.assertEqual(evidence["status"], "passed")
            self.assertEqual(evidence["oracle_kind"], kind)

    def test_placement_verbal_near_duplicates_and_missing_passage_remain_blocked(self):
        root = PLACEMENT_SOURCE.parent
        verbal = _static_assignment(root / "aptitude_question_bank.py", "VERBAL_QUESTIONS")
        placement = {item["id"]: item for item in placement_literal_rows()}
        for source_id, placement_id in (("VQ-001", "pa-q-0011"), ("VQ-002", "pa-q-0012")):
            original = next(item for item in verbal if item.get("id") == source_id)
            candidate = placement[placement_id]
            normalize_prompt = lambda value: value.rstrip(":.!? ").casefold()
            self.assertEqual(normalize_prompt(original["question"]), normalize_prompt(candidate["question"]))
            self.assertEqual(original["options"], candidate["options"])
            evidence = verify_placement_projection(candidate)
            self.assertEqual(evidence["status"], "blocked")
            self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

        reading = placement["pa-q-0013"]
        self.assertNotIn("passage", reading)
        self.assertIn("A short passage says", reading["question"])
        evidence = verify_placement_projection(reading)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placement_blood_relation_key_assumes_an_unstated_shared_mother(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0009")
        full_siblings = {"mother_of_A": "C", "mother_of_B": "C", "father_of_C": "D"}
        paternal_half_siblings = {"mother_of_A": "X", "mother_of_B": "C", "father_of_A": "Y",
                                  "father_of_B": "Y", "father_of_C": "D"}
        self.assertEqual(full_siblings["mother_of_A"], "C")
        self.assertNotEqual(paternal_half_siblings["mother_of_A"], "C")
        self.assertEqual(paternal_half_siblings["father_of_A"], paternal_half_siblings["father_of_B"])
        # Both models satisfy the wording, but only the first makes D A's grandparent.
        self.assertEqual(row["correct_answer"], "Grandson")
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placement_row_seating_constraints_allow_two_left_neighbors(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0010")
        arrangements = [list("DAEBC"), list("DEABC")]

        def satisfies_stated_constraints(order):
            position = {person: order.index(person) for person in "ABCDE"}
            return position["D"] < position["A"] < position["B"] < position["C"]

        self.assertTrue(all(satisfies_stated_constraints(order) for order in arrangements))
        left_neighbors = [order[order.index("B") - 1] for order in arrangements]
        self.assertEqual(left_neighbors, ["E", "A"])
        self.assertEqual(row["correct_answer"], "A")
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placement_series_answer_is_conditional_on_stated_difference_rule(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0007")
        terms = [2, 6, 12, 20, 30]
        differences = [right - left for left, right in zip(terms, terms[1:])]
        self.assertEqual(differences, [4, 6, 8, 10])
        conditional_next = terms[-1] + differences[-1] + 2
        self.assertEqual(conditional_next, 42)
        self.assertEqual(row["correct_answer"], str(conditional_next))
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placement_coding_row_matches_each_letter_shift(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0008")
        coded = "".join(chr(ord(letter) + 1) for letter in "DOG")
        self.assertEqual(coded, "EPH")
        self.assertEqual(row["correct_answer"], coded)
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placement_ratio_and_reciprocal_identity_rows_match_exact_math(self):
        rows = {item["id"]: item for item in placement_literal_rows()}
        ratio = rows["pa-q-0005"]
        boys = Fraction(7, 7 + 5) * 36
        self.assertEqual(boys, Fraction(21))
        self.assertEqual(ratio["correct_answer"], "21")

        algebra = rows["pa-q-0006"]
        square_sum = Fraction(5) ** 2 - 2
        self.assertEqual(square_sum, Fraction(23))
        self.assertEqual(algebra["correct_answer"], "23")

        for row, kind in ((ratio, "ratio_count"), (algebra, "reciprocal_square_sum")):
            evidence = verify_placement_projection(row)
            self.assertEqual(evidence["status"], "passed")
            self.assertEqual(evidence["oracle_kind"], kind)

    def test_placement_discount_speed_and_work_rows_match_exact_units(self):
        rows = {item["id"]: item for item in placement_literal_rows()}
        discount = rows["pa-q-0001"]
        effective_discount = (1 - Fraction(4, 5) * Fraction(9, 10)) * 100
        self.assertEqual(effective_discount, Fraction(28))
        self.assertEqual(discount["correct_answer"], "28%")

        train = rows["pa-q-0002"]
        speed_kmh = Fraction(180, 12) * Fraction(18, 5)
        self.assertEqual(speed_kmh, Fraction(54))
        self.assertEqual(train["correct_answer"], "54 km/h")

        work = rows["pa-q-0003"]
        total_worker_days = 6 * 15
        self.assertEqual(Fraction(total_worker_days, 10), Fraction(9))
        self.assertEqual(work["correct_answer"], "9 days")

        for row, kind in ((discount, "successive_discount"), (train, "train_pole_speed"),
                          (work, "inverse_work_rate")):
            evidence = verify_placement_projection(row)
            self.assertEqual(evidence["status"], "passed")
            self.assertEqual(evidence["oracle_kind"], kind)

    def test_placement_savings_row_matches_exact_fraction_arithmetic(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0017")
        original_income = Fraction(100)
        original_spending = original_income * Fraction(3, 4)
        new_income = original_income * Fraction(6, 5)
        new_spending = original_spending * Fraction(11, 10)
        increase = (new_income - new_spending - (original_income - original_spending))
        relative_increase_percent = increase / (original_income - original_spending) * 100
        self.assertEqual(relative_increase_percent, Fraction(50))
        self.assertEqual(row["correct_answer"], "50%")
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "passed")
        self.assertEqual(evidence["oracle_kind"], "savings_change_percent")

    def test_placement_odd_one_out_row_has_unique_composite_option(self):
        row = next(item for item in placement_literal_rows() if item.get("id") == "pa-q-0018")
        values = [int(value) for value in row["options"]]

        def is_prime(value):
            return value > 1 and all(value % divisor for divisor in range(2, int(value**0.5) + 1))

        composites = [value for value in values if not is_prime(value)]
        self.assertEqual(composites, [9])
        self.assertEqual(row["correct_answer"], str(composites[0]))
        evidence = verify_placement_projection(row)
        self.assertEqual(evidence["status"], "blocked")
        self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")

    def test_source_digest_and_projection_not_exported(self):
        raw = sample()
        before = deepcopy(raw)
        report = audit(raw)
        record = report["packs"][QA]["exact_oracle_passes"][0]
        self.assertEqual(record["source_sha256"], digest(raw))
        self.assertEqual(set(record), {"id", "source_sha256", "projection_sha256", "oracle_kind"})
        self.assertFalse(report["publication_authorized"])
        self.assertFalse(report["independent_reservation_authorized"])
        self.assertEqual(raw, before)
        self.assertNotIn("What is 20%", json.dumps(report))

    def test_all_explicit_pack_contracts(self):
        for pack in PACKS:
            report = audit(sample(pack), pack=pack)
            self.assertEqual(report["packs"][pack]["counts"]["exact_oracle_passed"], 1)

    def test_conflicting_keys_are_blocked(self):
        for row in (sample(answer="A"), sample(correct_index=0), sample(answer_key="A"),
                    sample(correct_option_id="Z"), sample(correct_answer="25")):
            counts = audit(row)["packs"][QA]["counts"]
            self.assertEqual(counts["source_key_conflict_or_missing"], 1)
            self.assertNotIn("exact_oracle_passed", counts)

    def test_missing_difficulty_is_not_invented(self):
        row = sample()
        del row["difficulty"]
        counts = audit(row)["packs"][QA]["counts"]
        self.assertEqual(counts["source_key_fields_agree"], 1)
        self.assertEqual(counts["projection_schema_blocked"], 1)
        self.assertEqual(counts["missing_source_difficulty"], 1)

    def test_agreement_is_not_correctness(self):
        counts = audit(sample(correct_option_id="A", correct_answer="25", answer="A"))["packs"][QA]["counts"]
        self.assertEqual(counts["source_key_fields_agree"], 1)
        self.assertEqual(counts["oracle:declared_answer_disagrees_with_oracle"], 1)

    def test_no_oracle_is_not_a_pass(self):
        counts = audit(sample(question="An unsupported fixture wording."))["packs"][QA]["counts"]
        self.assertEqual(counts["oracle:no_exact_deterministic_oracle"], 1)
        self.assertNotIn("exact_oracle_passed", counts)

    def test_invalid_choice_and_format(self):
        for raw in (sample(options={"A": "1", "B": "2"}),
                    sample(options={"A": "Option 1", "B": "Option 2", "C": "Option 3", "D": "Option 4"}),
                    sample(options={"A": "30", "B": "30", "C": "40", "D": "50"})):
            self.assertEqual(audit(raw)["packs"][QA]["counts"]["invalid_choice_envelope"], 1)
        self.assertEqual(audit(sample(type="coding"))["packs"][QA]["counts"]["unsupported_source_format"], 1)

    def test_cross_pack_reordered_family_and_duplicate_id(self):
        first, second = sample(), sample(LR)
        second.update(options={"D": "25", "C": "30", "B": "40", "A": "50"}, answer_key="C")
        report = audit_packs({QA: [first], LR: [second], VA: []})
        self.assertEqual(report["duplicate_exact_family_groups"], 1)
        for pack in (QA, LR):
            self.assertEqual(report["packs"][pack]["counts"]["identity_or_family_blocked"], 1)
        second = sample(LR, id=first["id"], question="Different question")
        report = audit_packs({QA: [first], LR: [second], VA: []})
        self.assertEqual(report["duplicate_id_groups"], 1)
        self.assertEqual(report["packs"][QA]["counts"]["identity_or_family_blocked"], 1)

    def test_all_three_sources_required_and_file_hash_exact(self):
        with self.assertRaises(ValueError):
            audit_packs({QA: []})
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for pack in PACKS:
                payload = json.dumps({"questions": []}).encode()
                (root / pack).write_bytes(payload)
            report = audit_directory(root)
            self.assertEqual(report["packs"][QA]["file_sha256"], sha256(payload).hexdigest())
            (root / VA).unlink()
            with self.assertRaises(FileNotFoundError):
                audit_directory(root)


def test_existing_clock_calendar_sources_match_exact_arithmetic_and_expose_duplicates():
    """A source audit is not approval or reservation of independent inventory."""
    from datetime import date, timedelta

    root = PLACEMENT_SOURCE.parent / "content" / "aptitude"
    sources = [json.loads((root / name).read_text(encoding="utf-8")) for name in
               ("clocks_calendars.json", "clocks_calendars_basics.json")]
    assert all(source["trust_status"] == "UNVERIFIED" for source in sources)
    rows = {row["id"]: row for source in sources for row in source["practice"]}
    assert len(rows) == 14

    def clock_angle(hour, minute):
        hour_position = Fraction(30 * (hour % 12)) + Fraction(minute, 2)
        minute_position = 6 * minute
        difference = abs(hour_position - minute_position) % 360
        return min(difference, 360 - difference)

    def keyed_number(row):
        text = row["options"][row["correct_answer"]]
        return Fraction(text.split()[0].replace("°", ""))

    for item_id, hour, minute in (("CLK-PRACTICE-001", 3, 0),
                                   ("CLK-PRACTICE-002", 6, 30),
                                   ("CLK-PRACTICE-006", 3, 0),
                                   ("CLK-PRACTICE-007", 6, 0),
                                   ("CCB-PRACTICE-003", 6, 0),
                                   ("CCB-PRACTICE-007", 10, 10)):
        assert keyed_number(rows[item_id]) == clock_angle(hour, minute)

    assert keyed_number(rows["CCB-PRACTICE-001"]) == Fraction(360, 60)
    assert keyed_number(rows["CCB-PRACTICE-002"]) == Fraction(360, 12)
    # Count overlaps in [12:00, next 12:00); including both endpoints double-counts noon/midnight.
    overlap_interval = Fraction(360, 1) / (Fraction(6) - Fraction(1, 2))
    overlaps = [n * overlap_interval for n in range(12) if n * overlap_interval < 12 * 60]
    closed_overlaps = [n * overlap_interval for n in range(12) if n * overlap_interval <= 12 * 60]
    assert len(overlaps) == keyed_number(rows["CLK-PRACTICE-003"]) == 11
    assert len(closed_overlaps) == 12
    # The source omits endpoint convention; the key only matches the half-open count.
    assert "12 hours" in rows["CLK-PRACTICE-003"]["question"]

    for item_id in ("CLK-PRACTICE-004", "CCB-PRACTICE-004"):
        assert keyed_number(rows[item_id]) == 365 % 7
    for item_id, years in (("CLK-PRACTICE-005", (1900, 2001, 2010, 2016)),
                           ("CCB-PRACTICE-005", (1900, 2000, 2100, 1902))):
        leap_years = [year for year in years if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)]
        assert leap_years == [int(rows[item_id]["options"][rows[item_id]["correct_answer"]])]
    assert rows["CCB-PRACTICE-006"]["options"][rows["CCB-PRACTICE-006"]["correct_answer"]] == (
        date(2027, 1, 4) + timedelta(days=45)
    ).strftime("%A")
    assert rows["CLK-PRACTICE-001"]["question"] == rows["CLK-PRACTICE-006"]["question"]
    assert clock_angle(6, 0) == keyed_number(rows["CLK-PRACTICE-007"]) == keyed_number(rows["CCB-PRACTICE-003"])


def test_existing_boat_sources_use_compatible_relative_speeds():
    """Check existing keys while retaining their unverified source status."""
    root = PLACEMENT_SOURCE.parent / "content" / "aptitude"
    sources = [json.loads((root / name).read_text(encoding="utf-8")) for name in
               ("boats_streams.json", "boats_streams_basics.json")]
    assert all(source["trust_status"] == "UNVERIFIED" for source in sources)
    rows = {row["id"]: row for source in sources for row in source["practice"]}
    assert len(rows) == 14

    def keyed_value(item_id):
        row = rows[item_id]
        return Fraction(row["options"][row["correct_answer"]].split()[0])

    # Values come from the stated still-water and stream speeds, in km/h.
    for item_id, boat, stream, direction in (
        ("BOAT-PRACTICE-001", 15, 3, 1), ("BOAT-PRACTICE-002", 10, 2, -1),
        ("BOAT-PRACTICE-006", 10, 2, 1), ("BOAT-PRACTICE-007", 10, 2, -1),
        ("BST-PRACTICE-001", 12, 3, 1), ("BST-PRACTICE-002", 10, 4, -1),
        ("BST-PRACTICE-006", 12, 3, 1), ("BST-PRACTICE-007", 12, 3, -1),
    ):
        assert boat > stream > 0
        assert keyed_value(item_id) == boat + direction * stream

    for item_id, downstream, upstream, requested in (
        ("BOAT-PRACTICE-003", 22, 14, "boat"), ("BOAT-PRACTICE-004", 22, 14, "stream"),
        ("BST-PRACTICE-003", 20, 12, "boat"), ("BST-PRACTICE-004", 18, 10, "stream"),
    ):
        expected = Fraction(downstream + upstream, 2) if requested == "boat" else Fraction(downstream - upstream, 2)
        assert keyed_value(item_id) == expected
    assert keyed_value("BOAT-PRACTICE-005") == Fraction(24, 12)
    assert keyed_value("BST-PRACTICE-005") == Fraction(30, 15)
    # Equivalent parameters and requested quantity do not constitute fresh independent families.
    assert keyed_value("BST-PRACTICE-001") == keyed_value("BST-PRACTICE-006")
    assert keyed_value("BOAT-PRACTICE-002") == keyed_value("BOAT-PRACTICE-007")


def test_existing_age_source_uses_positive_ages_and_consistent_time_shifts():
    source = json.loads((PLACEMENT_SOURCE.parent / "content" / "aptitude" / "ages.json").read_text(encoding="utf-8"))
    assert source["trust_status"] == "UNVERIFIED"
    rows = {row["id"]: row for row in source["practice"]}
    assert len(rows) == 7

    def keyed_age(item_id):
        row = rows[item_id]
        return Fraction(row["options"][row["correct_answer"]].split()[0])

    assert keyed_age("AGE-PRACTICE-001") == 20 - 4
    assert keyed_age("AGE-PRACTICE-002") == 36 - 22
    assert keyed_age("AGE-PRACTICE-003") == Fraction(15 * 5, 3)
    assert keyed_age("AGE-PRACTICE-004") == Fraction(48, 3 + 1)
    for item_id in ("AGE-PRACTICE-005", "AGE-PRACTICE-006"):
        younger = keyed_age(item_id)
        older = younger * Fraction(5, 4)
        assert younger > 0 and (younger + 5) / (older + 5) == Fraction(5, 6)
    son = keyed_age("AGE-PRACTICE-007")
    assert son > 0 and 3 * son + 12 == 2 * (son + 12)
    # The two ratio/shift prompts encode the same mathematical family.
    assert keyed_age("AGE-PRACTICE-005") == keyed_age("AGE-PRACTICE-006")


def test_existing_percentage_source_reviews_are_hash_bound_and_exact():
    """Audit original draft rows without emitting their choices or keys."""
    import math
    import re

    pack = QA
    source = PLACEMENT_SOURCE.parent / "intake" / "New folder" / pack
    rows = json.loads(source.read_text(encoding="utf-8-sig"))["questions"]
    # Source digests bind the positional quantities to the exact authored wording.
    source_hashes = {
        "QA-451": "3adea29873116ed2eaab3ecfe080244d5a43ec8e419693290c452e33959fab92",
        "QA-452": "fe1b26938dc046c7ef2586514c36e27abab244a33418d6b879953747bd626e33",
        "QA-453": "2c13a3ef103d20ae42c9f133e75778f809befb69da36a3721d1722cd857c5f90",
        "QA-454": "55c5e01c77fd8ddb7416f82e386a6980d9f002421257e491e7f79f5c3772e13c",
        "QA-455": "49abf66963a6dcc43623ff6b6dec62d6321604dafa0111a5ea4e1c373abe95ac",
        "QA-456": "9a353a3185c03fe24f85f67f84bcd90c34c557d591c6abb3476ca9261b818b5e",
        "QA-457": "a861f4e1319dc3100f84406e7747249cdcca8b84f444f41baff945f3a7984f07",
        "QA-458": "653a0cdc86c9ebfc234a9db19a8714fcf3c59e548681b12e9c9a2d2f93bf66d6",
    }
    from scripts.audit_aptitude_intake import _source_projection

    for identifier, expected_hash in source_hashes.items():
        selected = [row for row in rows if row.get("id") == identifier]
        if len(selected) != 1 or digest(selected[0]) != expected_hash:
            raise AssertionError(f"{identifier}: source identity changed or is ambiguous")
        row = selected[0]
        projection, error = _source_projection(row, pack)
        if error or projection is None:
            raise AssertionError(f"{identifier}: source choice envelope is invalid")
        numbers = [Fraction(value.replace(",", "")) for value in re.findall(r"\d[\d,]*(?:\.\d+)?", row["question"])]
        if identifier == "QA-451" and len(numbers) == 3:
            increase, decrease, final = numbers
            if not (0 <= increase <= 100 and 0 <= decrease < 100 and final > 0):
                raise AssertionError(f"{identifier}: unsupported rate or final amount")
            expected = final / ((1 + increase / 100) * (1 - decrease / 100))
        elif identifier == "QA-452" and len(numbers) == 4:
            population, share, first_rate, second_rate = numbers
            if population <= 0 or not all(0 <= value <= 100 for value in (share, first_rate, second_rate)):
                raise AssertionError(f"{identifier}: invalid population or rate")
            expected = (share * first_rate + (100 - share) * second_rate) / 100
        elif identifier == "QA-453" and len(numbers) == 2:
            discount, profit = numbers
            if not (0 <= discount < 100 and profit >= 0):
                raise AssertionError(f"{identifier}: unsupported discount or profit")
            expected = ((1 + profit / 100) / (1 - discount / 100) - 1) * 100
        elif identifier == "QA-454" and len(numbers) == 3:
            cost, selling, increase = numbers
            if not (cost > 0 and selling > 0 and 0 <= increase <= 100):
                raise AssertionError(f"{identifier}: invalid prices or rate")
            expected = (selling - cost * (1 + increase / 100)) / selling * 100
        elif identifier == "QA-455" and len(numbers) == 3:
            selling, profit, loss = numbers
            if not (selling > 0 and 0 <= profit <= 100 and 0 <= loss < 100):
                raise AssertionError(f"{identifier}: invalid selling amount or rate")
            total_cost = selling / (1 + profit / 100) + selling / (1 - loss / 100)
            expected = (2 * selling - total_cost) / total_cost * 100
        elif identifier == "QA-456" and len(numbers) == 5:
            first, second, moved, new_first, new_second = numbers
            denominator = new_second * first - new_first * second
            if min(numbers) <= 0 or denominator == 0:
                raise AssertionError(f"{identifier}: invalid ratio constraints")
            scale = moved * (new_second + new_first) / denominator
            if scale.denominator != 1 or first * scale - moved <= 0 or second * scale + moved <= 0:
                raise AssertionError(f"{identifier}: invalid team-size solution")
            expected = (first + second) * scale
        elif identifier == "QA-457" and len(numbers) == 5:
            first, second, third, fourth, total = numbers
            if min(numbers) <= 0:
                raise AssertionError(f"{identifier}: invalid ratios or total")
            expected = total * second * fourth / (first * third + second * third + second * fourth)
        elif identifier == "QA-458" and len(numbers) == 4:
            r1, m1, r2, m2 = numbers
            if any(value.denominator != 1 for value in numbers):
                raise AssertionError(f"{identifier}: noninteger remainder parameters")
            r1, m1, r2, m2 = map(int, numbers)
            if not (m1 > 1 and m2 > 1 and 0 <= r1 < m1 and 0 <= r2 < m2):
                raise AssertionError(f"{identifier}: invalid remainder constraints")
            solutions = [x for x in range(1, math.lcm(m1, m2) + 1) if x % m1 == r1 and x % m2 == r2]
            if len(solutions) != 1:
                raise AssertionError(f"{identifier}: no unique residue in the cycle")
            expected = Fraction(solutions[0])
        else:
            raise AssertionError(f"{identifier}: unexpected numeric structure")
        choices = []
        for choice in projection["options"]:
            if identifier == "QA-455":
                text = choice.strip().casefold()
                kinds = re.findall(r"\b(profit|loss)\b", text)
                percentages = re.findall(r"(-?\d+(?:\.\d+)?)\s*%", text)
                if len(kinds) == 1 and len(percentages) == 1:
                    magnitude = Fraction(percentages[0])
                    if magnitude < 0:
                        raise AssertionError(f"{identifier}: invalid signed choice")
                    choices.append(magnitude if kinds[0] == "profit" else -magnitude)
                elif not percentages and text.startswith("no profit") and set(kinds) == {"profit", "loss"}:
                    choices.append(Fraction(0))
                else:
                    raise AssertionError(f"{identifier}: unsupported choice semantics")
            elif identifier in {"QA-456", "QA-457", "QA-458"}:
                match = re.fullmatch(r"([\d,]+)(?:\s+(?:units|members|people))?", choice.strip(), flags=re.I)
                if not match:
                    raise AssertionError(f"{identifier}: unsupported numeric choice format")
                choices.append(Fraction(match.group(1).replace(",", "")))
            else:
                match = re.fullmatch(r"(?:Rs\.?\s*)?(-?[\d,]+(?:\.\d+)?)\s*%?", choice.strip())
                if not match:
                    raise AssertionError(f"{identifier}: unsupported choice format")
                choices.append(Fraction(match.group(1).replace(",", "")))
        if len(set(choices)) != 4 or choices.count(expected) != 1 or choices[projection["correct_index"]] != expected:
            raise AssertionError(f"{identifier}: source key does not match one unique exact result")
