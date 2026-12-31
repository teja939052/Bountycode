"""Load explicitly staged Kinetic lessons into the existing formative registry.

This is not a publication mechanism. The existing lesson_available gate
still requires TRUSTED + PUBLISHED in production. This intake is draft-only.
"""
import json
from pathlib import Path
from app.services.skill_taxonomy import is_canonical

INTAKE = Path(__file__).resolve().parents[2] / "data" / "intake" / "experience_v1" / "consolidated"
POST_LOCK_DRAFT_FILES = (
    INTAKE / "kinetic_expansion01_applied_gaps.json",
    INTAKE / "kinetic_expansion02_systems_and_reasoning.json",
    INTAKE / "kinetic_rollout_closure_v1.json",
    INTAKE / "forge_prd_v15_increment.json",
)

DRAFT_FILES = (
    INTAKE / "kinetic_cross_subject_v1.json",
    INTAKE / "kinetic_beginner_v2.json",
    INTAKE / "kinetic_ct_v2.json",
    INTAKE / "kinetic_pseudocode_v2.json",
    INTAKE / "kinetic_c_v2_core.json",
    INTAKE / "kinetic_c_v2_mechanisms.json",
    INTAKE / "kinetic_c_v2_systems.json",
    INTAKE / "kinetic_cpp_v2_batch01.json",
    INTAKE / "kinetic_cpp_v2_batch02_core.json",
    INTAKE / "kinetic_cpp_v2_batch02_expansion.json",
    INTAKE / "kinetic_cpp_v2_batch03.json",
    INTAKE / "kinetic_python_v2_core.json",
    INTAKE / "kinetic_python_v2_expansion.json",
    INTAKE / "kinetic_python_v2_transfer.json",
    INTAKE / "kinetic_java_v2_core.json",
    INTAKE / "kinetic_java_v2_application.json",
    INTAKE / "kinetic_java_v2_transfer.json",
    INTAKE / "kinetic_dsa_prerequisites_v2_core.json",
    INTAKE / "kinetic_dsa_prerequisites_v2_reasoning.json",
    INTAKE / "kinetic_dsa_v3_numeric_prerequisites.json",
    INTAKE / "kinetic_dsa_v3_reasoning_prerequisites.json",
    INTAKE / "kinetic_dsa_v3_two_pointers_core.json",
    INTAKE / "kinetic_dsa_v3_two_pointers_transfer.json",
    INTAKE / "kinetic_dsa_v3_scan.json",
    INTAKE / "kinetic_dsa_v3_hashing.json",
    INTAKE / "kinetic_dsa_v3_sliding_window.json",
    INTAKE / "kinetic_dsa_v3_prefix.json",
    INTAKE / "kinetic_dsa_v3_binary_search.json",
    INTAKE / "kinetic_dsa_v3_sorting.json",
    INTAKE / "kinetic_dsa_v3_linked_list.json",
    INTAKE / "kinetic_dsa_v3_stack.json",
    INTAKE / "kinetic_dsa_v3_queue.json",
    INTAKE / "kinetic_dsa_v3_heap_core.json",
    INTAKE / "kinetic_dsa_v4_heap_transfer.json",
    INTAKE / "kinetic_dsa_v4_intervals.json",
    INTAKE / "kinetic_dsa_v4_recursion.json",
    INTAKE / "kinetic_dsa_v4_backtracking.json",
    INTAKE / "kinetic_dsa_v4_tree.json",
    INTAKE / "kinetic_dsa_v4_bst.json",
    INTAKE / "kinetic_dsa_v4_trie.json",
    INTAKE / "kinetic_dsa_v4_graph.json",
    INTAKE / "kinetic_dsa_v4_graph_order.json",
    INTAKE / "kinetic_dsa_v4_dsu.json",
    INTAKE / "kinetic_dsa_v4_greedy.json",
    INTAKE / "kinetic_dsa_v4_dp.json",
    INTAKE / "kinetic_dsa_v4_matrix_bits.json",
    INTAKE / "kinetic_dsa_v4_range_search_sort.json",
    INTAKE / "kinetic_quant_v2_foundations.json",
    INTAKE / "kinetic_reasoning_v2_foundations.json",
    INTAKE / "kinetic_verbal_v2_foundations.json",
    INTAKE / "kinetic_interview_v2_foundations.json",
    INTAKE / "kinetic_dbms_v2_foundations.json",
    INTAKE / "kinetic_os_v2_foundations.json",
    INTAKE / "kinetic_cn_v2_foundations.json",
    INTAKE / "kinetic_sql_v2_foundations.json",
    INTAKE / "kinetic_oop_v2_foundations.json",
    INTAKE / "kinetic_git_se_v2_foundations.json",
    INTAKE / "kinetic_reasoning_v2_extension.json",
    INTAKE / "kinetic_verbal_v2_extension.json",
    INTAKE / "kinetic_quant_v2_extension.json",
    INTAKE / "kinetic_interview_v2_extension.json",
    INTAKE / "kinetic_batch09_cross_subject_drafts.json",
    INTAKE / "kinetic_dsa_v5_hashing_pointers_dp.json",
    INTAKE / "kinetic_dsa_v5_matrix_bits_windows_prefix.json",
    INTAKE / "kinetic_dsa_v5_search_sort_graph.json",
    INTAKE / "kinetic_quant_v3_batch12.json",
    INTAKE / "kinetic_reasoning_v3_batch12.json",
    INTAKE / "kinetic_verbal_v3_batch12.json",
    INTAKE / "kinetic_quant_v3_closure.json",
    INTAKE / "kinetic_reasoning_v3_closure.json",
    INTAKE / "kinetic_verbal_v3_closure.json",
    INTAKE / "kinetic_sql_v3_closure.json",
    INTAKE / "kinetic_dbms_v3_closure.json",
    INTAKE / "kinetic_os_v3_closure.json",
    INTAKE / "kinetic_cn_v3_closure.json",
    INTAKE / "kinetic_oop_v3_closure.json",
    INTAKE / "kinetic_git_se_v3_closure.json",
    INTAKE / "kinetic_interview_v3_closure.json",
    INTAKE / "kinetic_beginner_v3_closure.json",
    INTAKE / "kinetic_shared_programming_v3_closure.json",
    *POST_LOCK_DRAFT_FILES,
)

def load_kinetic_intake():
    rows = []
    for draft_file in DRAFT_FILES:
        if not draft_file.is_file():
            raise FileNotFoundError(f"Registered Kinetic intake is missing: {draft_file.name}")
        batch = json.loads(draft_file.read_text(encoding="utf-8"))
        if not isinstance(batch, list):
            raise ValueError(f"Kinetic intake must be a list: {draft_file.name}")
        rows.extend(batch)
    result = {}
    seen_planning = set()
    for row in rows:
        slug = row["slug"]
        if not slug.startswith("kinetic.") or slug != row["lesson_id"] or slug in result:
            raise ValueError(f"Invalid or duplicate intake identity: {slug}")
        if row["trust_status"] != "UNVERIFIED" or row["publication_status"] != "UNPUBLISHED":
            raise ValueError(f"Draft intake cannot promote content: {slug}")
        if not is_canonical(row["skill_id"]):
            raise ValueError(f"Unmapped skill: {slug}")
        planning = row["planning_id"]
        if planning in seen_planning:
            raise ValueError(f"Duplicate intake planning identity: {planning}")
        seen_planning.add(planning)
        result[slug] = row
    return result
