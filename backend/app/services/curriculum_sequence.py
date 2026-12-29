"""One deterministic presentation and priority projection over canonical skills.
No new skill IDs, grading authority, release decisions, or employer frequency claims.
"""
from collections import defaultdict
from graphlib import TopologicalSorter
from app.services.skill_taxonomy import CANONICAL_SKILL_DOMAINS, all_canonical_ids
from app.services.prerequisite_graph import SKILL_PREREQUISITES

VERSION = "placement-curriculum-v1"
# Ordered instructional anchors, not new concepts or claims of actual exam frequency.
# Every unlisted canonical skill remains in the breadth stage.
FOUNDATIONS = {
    "computational_thinking": "understanding_problems inputs_outputs problem_decomposition sequential_execution variables_state arithmetic_expressions boolean_logic comparisons_conditions decision_making iteration loop_boundaries functions_decomposition dry_running",
    "pseudocode": "variables_state arithmetic_expressions comparisons_conditions boolean_logic nested_conditions iteration arrays strings functions dry_running tracing",
    "coding": "variables types input_output expressions booleans comparisons conditions branching loops while for_loops nested_loops functions parameters return scope arrays strings debugging",
    "c": "variables operators conditionals loops functions arrays_c strings_c pointers memory_addresses",
    "cpp": "classes_objects encapsulation constructors_destructors inheritance polymorphism",
    "python": "variables expressions conditionals loops functions lists strings dictionaries sets scope",
    "java": "jre_jdk jvm_architecture bytecode classes_objects_java static_keyword access_modifiers strings arrays inheritance_java",
    "dsa": "complexity big_o arrays strings linear_search sorting_basic hashing recursion",
    "aptitude": "number_systems divisibility_rules prime_factorization hcf_lcm fractions_decimals simplification percentage_fundamentals ratio_proportion averages",
    "reasoning": "logical classification series number_series analogies direction_sense ordering_ranking",
    "verbal": "grammar vocabulary reading_comprehension",
    "communication": "grammar_fundamentals vocabulary_building reading_comprehension",
    "sql": "queries select_projection where_filtering order_by_sorting limit_pagination",
    "cs_fundamentals": "oops databases sql complexity operating_systems networking",
    "os": "process_management process_scheduling memory_management file_systems",
    "networking": "osi_model tcp_ip_stack ip_addressing dns http_https",
    "architecture": "von_neumann_architecture cpu_components registers instruction_cycle memory_hierarchy",
    "internet": "client_server http_https dns tcp_ip",
    "software_engineering": "git_version_control branching_strategies testing_unit api_design",
    "sdlc": "sdlc_phases requirements agile testing",
    "projects": "design testing documentation",
    "system_design": "requirements_gathering high_level_design databases",
    "technical_interview": "problem_solving_approach communication_during_interview code_walkthrough complexity_explanation",
    "behavioral_interview": "star_method teamwork_stories failure_stories",
    "behavioral": "communication teamwork ownership",
    "interview": "technical communication problem_solving explanation",
    "resume": "content_quality formatting impact_statements",
}
MODELS = {
    "computational_thinking": "counters_accumulators nested_iteration test_case_construction boundary_conditions algorithm_correctness invariants time_space_complexity applying_to_unfamiliar",
    "pseudocode": "state_tracing accumulator_patterns counter_patterns nested_iteration conditional_execution recursive_execution scope_parameter_behavior boundary_termination off_by_one_detection output_prediction bug_identification",
    "coding": "loop_control recursion lists dicts sets collections error_handling exceptions files testing classes inheritance polymorphism encapsulation oop",
    "c": "dynamic_memory structs preprocessor file_io_c bitwise_operations_c undefined_behavior",
    "cpp": "stl_containers stl_algorithms templates operator_overloading smart_pointers exception_handling_cpp object_lifetime",
    "python": "mutable_immutable object_references list_comprehensions iterators generators oop_classes inheritance oop",
    "java": "interfaces abstract_classes method_overloading method_overriding exception_handling_java collections_framework streams_lambda multithreading packages final_keyword",
    "dsa": "frequency_counting prefix_sum difference_array two_pointers sliding_window fixed_sliding_window variable_sliding_window binary_search boundary_search sorting_efficient linked_list stack queue deque monotonic_stack trees bst heap bfs dfs graph_traversal shortest_path topological_sort union_find greedy backtracking dp invariants",
    "aptitude": "successive_percentage profit_loss marked_price_discounts simple_interest compound_interest work_rate combined_work time_work pipes_cisterns speed_time_distance relative_speed trains_boats_streams ages mixtures_alligation data_interpretation permutations_combinations probability algebra geometry_mensuration",
    "reasoning": "coding_decoding blood_relations seating_arrangements syllogisms deductive_elimination constraint_satisfaction analytical_reasoning data_sufficiency clocks_calendars puzzles logical_deductions input_output",
    "verbal": "sentence_correction para_jumbles verbal_reasoning business_communication email_etiquette",
    "communication": "sentence_correction para_jumbles verbal_reasoning presentation_skills group_discussion business_communication",
    "sql": "group_by_aggregation having_filter inner_join left_join right_join full_outer_join self_join subqueries correlated_subqueries exists_clause union_operations constraints normalization acid_transactions indexes",
    "os": "cpu_scheduling_algorithms deadlocks virtual_memory_paging concurrency_synchronization semaphores_mutex inter_process_communication",
    "networking": "subnetting routing switching dhcp ssl_tls firewalls load_balancing",
    "cs_fundamentals": "computer_architecture virtual_memory concurrency caching",
    "architecture": "cache_memory pipelining parallelism interrupts",
    "internet": "rest_api sockets ssl_tls network_security_basics cdn",
    "software_engineering": "merge_rebase testing_integration testing_e2e ci_cd_pipelines docker_basics code_review database_design",
    "sdlc": "scrum deployment maintenance",
    "projects": "architecture deployment",
    "system_design": "scalability caching load_balancing trade_offs detailed_design",
    "technical_interview": "edge_case_handling coding_interview_patterns debugging_interview whiteboard_coding",
    "behavioral_interview": "leadership_examples conflict_resolution adaptability ownership customer_focus",
    "behavioral": "problem_solving leadership conflict_resolution adaptability time_management",
    "interview": "depth tradeoff_reasoning",
    "resume": "tailoring ats_optimization keyword_usage",
}
STAGES = ("foundation", "models", "breadth")
BASIS = "Editorial prerequisite-aware learning order, prioritizing distinct associations and records in founder-authorized reference banks. Not measured employer exam frequency."

def _anchors(table):
    return {domain + "." + key: idx for domain, keys in table.items() for idx, key in enumerate(keys.split())}

def reference_signal(inventory, known_companies=()):
    """Count distinct authorized source record identities, not unique exam questions."""
    counts = defaultdict(set)
    tags = defaultdict(set)
    allowed = set(known_companies)
    for item, _, _ in inventory.values():
        sid, identity = item.get("canonical_skill"), item.get("id")
        if sid and identity:
            counts[sid].add(identity)
            tags[sid].update(set(item.get("companies") or ()) & allowed)
    return {sid: (len(ids), len(tags[sid])) for sid, ids in counts.items()}

def build_sequence(inventory=None, known_companies=()):
    """Topological, complete order over the existing canonical registry."""
    canonical = list(all_canonical_ids())
    ids = set(canonical)
    original = {sid: i for i, sid in enumerate(canonical)}
    anchors, models = _anchors(FOUNDATIONS), _anchors(MODELS)
    if (set(anchors) | set(models)) - ids:
        raise ValueError("Curriculum anchors must be canonical skill IDs")
    signal = reference_signal(inventory or {}, known_companies)
    graph = {sid: set(SKILL_PREREQUISITES.get(sid, {}).get("prerequisites", ())) & ids for sid in ids}
    # Promote actual prerequisites to the same or earlier instructional phase.
    phase = {sid: 0 if sid in anchors else 1 if sid in models or signal.get(sid,(0,0))[1] >= 2 or signal.get(sid,(0,0))[0] >= 5 else 2 for sid in ids}
    for sid in reversed(list(TopologicalSorter(graph).static_order())):
        for dep in graph[sid]:
            phase[dep] = min(phase[dep], phase[sid])
    # Within a phase, preserve prerequisite precedence and use source breadth for model ranking.
    sorter = TopologicalSorter(graph)
    sorter.prepare()
    ready = set(sorter.get_ready())
    result = {}
    domain_rank = defaultdict(int)
    while ready:
        def key(sid):
            count, companies = signal.get(sid, (0,0))
            return (phase[sid], anchors.get(sid, 999) if phase[sid] == 0 else 0,
                    -companies, -count, models.get(sid, 999), original[sid], sid)
        sid = min(ready, key=key)
        ready.remove(sid)
        domain, sub = sid.split(".",1)
        domain_rank[domain] += 1
        count, companies = signal.get(sid, (0,0))
        # Bounded preference only; independent evidence and eligibility win.
        priority = (1.0, 0.60 + 0.20 * min(companies, 5) / 5 + 0.10 * min(count, 20) / 20, 0.15)[phase[sid]]
        result[sid] = {"skill_id": sid, "title": CANONICAL_SKILL_DOMAINS[domain][sub],
                       "stage": STAGES[phase[sid]], "rank": len(result)+1,
                       "subject_rank": domain_rank[domain], "reference_records": count,
                       "source_company_tags": companies, "priority": priority,
                       "graph_defined": sid in SKILL_PREREQUISITES}
        sorter.done(sid)
        ready.update(sorter.get_ready())
    return result

def sequence_for_inventory(inventory):
    from app.services.company_lens import BLUEPRINTS, PLANNED
    return build_sequence(inventory, set(BLUEPRINTS) | set(PLANNED))

async def load_curriculum_sequence():
    """Reference source inventory is hash-bound and cached by its existing owner."""
    import asyncio
    from app.services.curated_revision import inventory
    try:
        rows, _ = await asyncio.to_thread(inventory)
    except (OSError, ValueError, TypeError, KeyError):
        rows = {}
    return sequence_for_inventory(rows)
