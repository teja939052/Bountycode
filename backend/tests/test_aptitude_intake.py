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

        for row, kind in ((stack, None), (search, "binary_search_sorted_array"),
                          (average, "monthly_sales_mean")):
            evidence = verify_placement_projection(row)
            if kind is None:
                self.assertEqual(evidence["status"], "blocked")
                self.assertEqual(evidence["blocked_reason"], "no_exact_deterministic_oracle")
            else:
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
