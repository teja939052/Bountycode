# BountyCode — canonical curriculum sequence (v1)

## Single learning contract

The source of truth is `backend/app/services/curriculum_sequence.py`, derived from the existing skill taxonomy and prerequisite graph. There are no fresh lesson IDs or duplicate curriculum stores. This is an instructional order, not proof of completed modules or measured company hiring frequency.

- **Foundations:** teach transferable tools and prerequisites before dependent models.
- **Priority models:** teach recurring problem structures, variations, and recognition. Editorial anchors plus at least two known source-company associations or five distinct reference records promote a concept; prerequisite promotion can also occur. Company tags and record counts are catalog signals, not historical exam probabilities. Live inventory may change the relative order.
- **A–Z coverage:** retain every other canonical skill and expose missing releases honestly.
- Parallel strands: programming/DSA, quantitative, reasoning, verbal, CS/SQL, professional/interview preparation; interleave these by actual time budget and eligible activities rather than requiring completion of an entire language before other subjects.
- Coding-foundations and internships use the existing goal scope; placement preparation spans all selected career subjects. Alternative languages do not duplicate shared DSA/concepts.
- Planner: bounded 18% curriculum preference on eligible lessons/practice only, no change to hard trust, publication, prerequisite, budget, obligations, mastery or grading gates. Reference fallback follows curriculum rank for configured goals, without granting mastery.
- Pathway, tracker, subject concept index, released lesson journey and guided practice consume the same ranked canonical IDs. Practice and lesson availability remain independent of reference counts. Company selection remains a relevance lens, not an alternate curriculum.
- For each module: reuse the existing renderer/adapter; use canonical skill ID, explicit prerequisite mapping, versioned content, seven instructional beats (Feel → Discover → Predict → Build → Break → Transfer → Return), recap/revision, source-bound visual worked models and progressive hints. Independent unassisted check, misconception-specific repair, fresh retest and review must remain server-authoritative. No XP or mastery on lesson completion alone. Do not publish drafts.
- Module authors should use the index below to locate/reconcile existing content first. Never generate a second module just because the tracker shows no released activity; check branch drafts and existing content ownership. No BountyOps changes.
- Baseline audit: 504 canonical skills / 27 domains; 248 explicit prerequisite graph entries, no dangling graph edges or cycles. Editorial fallback: 187 foundation, 209 priority models, 108 breadth. Missing graph entries are not a claim of complete prerequisite research; add reviewed dependencies through the canonical graph, not inside UI components.
- Verification: six new curriculum tests; 22 scheduler, five tracker, five subject tests passed in isolated source checkout. Python compilation and six changed/new TS/TSX files transpiled. Full application build, real reference inventory and authenticated browser flow not verified here.

## Complete authoring index (editorial fallback)

The order below is per subject with canonical IDs. Run the sequence with the authorized reference inventory for the current source-backed ranking; this document is a snapshot for authors, not a competing runtime registry.

### Coding

- **Foundations**: Variables & Assignment (`coding.variables`); Type System (`coding.types`); Input/Output (`coding.input_output`); Expressions (`coding.expressions`); Booleans (`coding.booleans`); Comparisons (`coding.comparisons`); Conditions (`coding.conditions`); Branching (`coding.branching`); Loops & Iteration (`coding.loops`); While Loops (`coding.while`); For Loops (`coding.for_loops`); Nested Loops (`coding.nested_loops`); Functions & Scope (`coding.functions`); Parameters (`coding.parameters`); Return Values (`coding.return`); Variable Scope (`coding.scope`); String Methods (`coding.strings`); Debugging (`coding.debugging`); Lists / Arrays (lang) (`coding.lists`); Arrays (`coding.arrays`); Sets (`coding.sets`); Classes (`coding.classes`); Inheritance (`coding.inheritance`); Polymorphism (`coding.polymorphism`); Encapsulation (`coding.encapsulation`); Memory Model (`coding.memory_model`); Boolean Logic (`coding.boolean`); Dictionaries (`coding.dictionaries`).
- **Priority models**: Loop Control (`coding.loop_control`); Recursion (`coding.recursion`); Dictionaries / Hash Maps (`coding.dicts`); Collections (`coding.collections`); Error Handling (`coding.error_handling`); Exceptions (`coding.exceptions`); File I/O (`coding.files`); Testing (`coding.testing`); OOP Concepts (`coding.oop`).
- **A–Z coverage**: Type Checking (`coding.type_checking`); Data Structures (lang) (`coding.data_structures`); JSON Parsing (`coding.json`); Modules & Imports (`coding.modules`); Version Control (`coding.git`); HTTP (`coding.http`); API Consumption (`coding.apis`); Naming (`coding.naming`); Conditionals (`coding.conditionals`); Return Values (`coding.return_values`); Composition (`coding.composition`); Data Organization (`coding.data_organization`).

### System Design

- **Foundations**: Requirements Gathering (`system_design.requirements_gathering`); High-Level Design (`system_design.high_level_design`); Database Design (`system_design.databases`).
- **Priority models**: Caching (`system_design.caching`); Scalability (`system_design.scalability`); Load Balancing (`system_design.load_balancing`); Trade-off Analysis (`system_design.trade_offs`); Detailed Design (`system_design.detailed_design`).
- **A–Z coverage**: Message Queues (`system_design.message_queues`); Microservices (`system_design.microservices`); SQL Design (`system_design.sql`); NoSQL Design (`system_design.nosql`).

### Behavioral

- **Foundations**: Communication (`behavioral.communication`); Teamwork (`behavioral.teamwork`); Ownership (`behavioral.ownership`).
- **Priority models**: Problem Solving (behavioral) (`behavioral.problem_solving`); Leadership (`behavioral.leadership`); Conflict Resolution (`behavioral.conflict_resolution`); Adaptability (`behavioral.adaptability`); Time Management (`behavioral.time_management`).
- **A–Z coverage**: Customer Focus (`behavioral.customer_focus`); Innovation (`behavioral.innovation`); Bias for Action (`behavioral.bias_for_action`).

### Interview

- **Foundations**: Technical Accuracy (`interview.technical`); Communication & Delivery (`interview.communication`); Problem Solving Approach (`interview.problem_solving`); Explanation Clarity (`interview.explanation`).
- **Priority models**: Answer Depth (`interview.depth`); Trade-off Reasoning (`interview.tradeoff_reasoning`).
- **A–Z coverage**: System Design Reasoning (`interview.system_design`).

### Resume

- **Foundations**: Content Quality (`resume.content_quality`); Formatting (`resume.formatting`); Impact Statements (`resume.impact_statements`).
- **Priority models**: Role Tailoring (`resume.tailoring`); ATS Optimization (`resume.ats_optimization`); Keyword Usage (`resume.keyword_usage`).

### Projects

- **Foundations**: System Design (`projects.design`); Testing (`projects.testing`); Documentation (`projects.documentation`).
- **Priority models**: Architecture (`projects.architecture`); Deployment (`projects.deployment`).

### Cs Fundamentals

- **Foundations**: Object-Oriented Programming (`cs_fundamentals.oops`); Databases (`cs_fundamentals.databases`); SQL (`cs_fundamentals.sql`); Operating Systems (`cs_fundamentals.operating_systems`); Networking (`cs_fundamentals.networking`); Complexity Analysis (`cs_fundamentals.complexity`).
- **Priority models**: Computer Architecture (`cs_fundamentals.computer_architecture`); Virtual Memory (`cs_fundamentals.virtual_memory`); Concurrency (`cs_fundamentals.concurrency`); Caching (`cs_fundamentals.caching`).
- **A–Z coverage**: CPU & Memory Hierarchy (`cs_fundamentals.cpu_memory_hierarchy`); Distributed Systems Basics (`cs_fundamentals.distributed_systems_basics`).

### Computational Thinking

- **Foundations**: Understanding Problems (`computational_thinking.understanding_problems`); Identifying Inputs and Outputs (`computational_thinking.inputs_outputs`); Problem Decomposition (`computational_thinking.problem_decomposition`); Pattern Recognition (`computational_thinking.pattern_recognition`); Abstraction (`computational_thinking.abstraction`); Algorithmic Thinking (`computational_thinking.algorithmic_thinking`); Sequential Execution (`computational_thinking.sequential_execution`); Values, Variables and State (`computational_thinking.variables_state`); Arithmetic Expressions (`computational_thinking.arithmetic_expressions`); Boolean Logic (`computational_thinking.boolean_logic`); Comparisons and Conditions (`computational_thinking.comparisons_conditions`); Logical Operators (`computational_thinking.logical_operators`); Short-Circuit Evaluation (`computational_thinking.short_circuit`); Decision-Making (`computational_thinking.decision_making`); Iteration and Repetition (`computational_thinking.iteration`); Loop Boundaries (`computational_thinking.loop_boundaries`); Counters and Accumulators (`computational_thinking.counters_accumulators`); Nested Iteration (`computational_thinking.nested_iteration`); Functions and Decomposition (`computational_thinking.functions_decomposition`); Parameters and Return Values (`computational_thinking.parameters_return`); Scope and State Changes (`computational_thinking.scope_state`); Pseudocode (`computational_thinking.pseudocode`); Flowcharts (`computational_thinking.flowcharts`); Dry Running and Tracing (`computational_thinking.dry_running`).
- **Priority models**: Debugging (`computational_thinking.debugging`); Test-Case Construction (`computational_thinking.test_case_construction`); Boundary Conditions (`computational_thinking.boundary_conditions`); Algorithm Correctness (`computational_thinking.algorithm_correctness`); Invariants (`computational_thinking.invariants`); Introductory Time and Space Complexity (`computational_thinking.time_space_complexity`); Comparing Alternative Solutions (`computational_thinking.comparing_alternatives`); Applying Computational Thinking to Unfamiliar Problems (`computational_thinking.applying_to_unfamiliar`).
- **A–Z coverage**: Debugging Approach (`computational_thinking.debugging_approach`); Complexity Awareness (`computational_thinking.complexity_awareness`).

### Os

- **Foundations**: Process Management (`os.process_management`); Process Scheduling (`os.process_scheduling`); Memory Management (`os.memory_management`); File Systems (`os.file_systems`).
- **Priority models**: CPU Scheduling Algorithms (`os.cpu_scheduling_algorithms`); Deadlocks (`os.deadlocks`); Virtual Memory & Paging (`os.virtual_memory_paging`); Concurrency & Synchronization (`os.concurrency_synchronization`); Semaphores & Mutex (`os.semaphores_mutex`); Inter-Process Communication (`os.inter_process_communication`).
- **A–Z coverage**: Segmentation (`os.segmentation`); Disk Scheduling (`os.disk_scheduling`); Virtualization (`os.virtualization`); Containerization Basics (`os.containerization_basics`).

### Networking

- **Foundations**: OSI Model (`networking.osi_model`); TCP/IP Stack (`networking.tcp_ip_stack`); IP Addressing (`networking.ip_addressing`); DNS (`networking.dns`); HTTP & HTTPS (`networking.http_https`).
- **Priority models**: Subnetting (`networking.subnetting`); Routing (`networking.routing`); Switching (`networking.switching`); DHCP (`networking.dhcp`); SSL/TLS (`networking.ssl_tls`); Firewalls (`networking.firewalls`); Load Balancing (`networking.load_balancing`).
- **A–Z coverage**: WebSockets (`networking.web_sockets`); GraphQL (`networking.graphql`); CDN (`networking.cdn`).

### Architecture

- **Foundations**: Von Neumann Architecture (`architecture.von_neumann_architecture`); CPU Components (`architecture.cpu_components`); Registers (`architecture.registers`); Instruction Cycle (`architecture.instruction_cycle`); Memory Hierarchy (`architecture.memory_hierarchy`).
- **Priority models**: Cache Memory (`architecture.cache_memory`); Pipelining (`architecture.pipelining`); Parallelism (`architecture.parallelism`); Interrupts (`architecture.interrupts`).
- **A–Z coverage**: ALU & Control Unit (`architecture.alu_control_unit`); SIMD & MISD (`architecture.simd_misd`); Storage Devices (`architecture.storage_devices`); I/O Devices (`architecture.io_devices`); Assembly Basics (`architecture.assembly_basics`).

### Software Engineering

- **Foundations**: Git Version Control (`software_engineering.git_version_control`); Branching Strategies (`software_engineering.branching_strategies`); Unit Testing (`software_engineering.testing_unit`); API Design (`software_engineering.api_design`).
- **Priority models**: Merge & Rebase (`software_engineering.merge_rebase`); Integration Testing (`software_engineering.testing_integration`); End-to-End Testing (`software_engineering.testing_e2e`); CI/CD Pipelines (`software_engineering.ci_cd_pipelines`); Docker Basics (`software_engineering.docker_basics`); Code Review (`software_engineering.code_review`); Database Design (`software_engineering.database_design`).
- **A–Z coverage**: Test-Driven Development (`software_engineering.test_driven_development`); Cloud Fundamentals (`software_engineering.cloud_fundamentals`); Deployment Strategies (`software_engineering.deployment_strategies`); Monitoring & Logging (`software_engineering.monitoring_logging`); System Design Basics (`software_engineering.system_design_basics`); Scalability Patterns (`software_engineering.scalability_patterns`); Documentation (`software_engineering.documentation`).

### Communication

- **Foundations**: Grammar Fundamentals (`communication.grammar_fundamentals`); Vocabulary Building (`communication.vocabulary_building`); Reading Comprehension (`communication.reading_comprehension`).
- **Priority models**: Sentence Correction (`communication.sentence_correction`); Para Jumbles (`communication.para_jumbles`); Verbal Reasoning (`communication.verbal_reasoning`); Presentation Skills (`communication.presentation_skills`); Group Discussion (`communication.group_discussion`); Business Communication (`communication.business_communication`).
- **A–Z coverage**: Email Etiquette (`communication.email_etiquette`); Resume Writing (`communication.resume_writing`); Cover Letter (`communication.cover_letter`).

### Technical Interview

- **Foundations**: Problem-Solving Approach (`technical_interview.problem_solving_approach`); Communication During Interview (`technical_interview.communication_during_interview`); Code Walkthrough (`technical_interview.code_walkthrough`); Complexity Explanation (`technical_interview.complexity_explanation`).
- **Priority models**: Edge Case Handling (`technical_interview.edge_case_handling`); Coding Interview Patterns (`technical_interview.coding_interview_patterns`); Debugging Interview (`technical_interview.debugging_interview`); Whiteboard Coding (`technical_interview.whiteboard_coding`).
- **A–Z coverage**: System Design Interview (`technical_interview.system_design_interview`); Pair Programming Interview (`technical_interview.pair_programming_interview`).

### Behavioral Interview

- **Foundations**: STAR Method (`behavioral_interview.star_method`); Teamwork Stories (`behavioral_interview.teamwork_stories`); Failure Stories (`behavioral_interview.failure_stories`).
- **Priority models**: Leadership Examples (`behavioral_interview.leadership_examples`); Conflict Resolution (`behavioral_interview.conflict_resolution`); Adaptability (`behavioral_interview.adaptability`); Ownership (`behavioral_interview.ownership`); Customer Focus (`behavioral_interview.customer_focus`).
- **A–Z coverage**: Stress Management (`behavioral_interview.stress_management`); Time Management (`behavioral_interview.time_management`).

### Sdlc

- **Foundations**: SDLC Phases (`sdlc.sdlc_phases`); Requirements Engineering (`sdlc.requirements`); Agile (`sdlc.agile`); Software Testing (`sdlc.testing`).
- **Priority models**: Scrum (`sdlc.scrum`); Deployment & CI/CD (`sdlc.deployment`); Maintenance & Support (`sdlc.maintenance`).
- **A–Z coverage**: Waterfall (`sdlc.waterfall`).

### Reasoning

- **Foundations**: Logical Reasoning (`reasoning.logical`); Series Recognition (`reasoning.series`); Number Series (`reasoning.number_series`); Direction Sense (`reasoning.direction_sense`); Classification (`reasoning.classification`); Analogies (`reasoning.analogies`); Ordering & Ranking (`reasoning.ordering_ranking`).
- **Priority models**: Coding-Decoding (`reasoning.coding_decoding`); Blood Relations (`reasoning.blood_relations`); Seating Arrangements (`reasoning.seating_arrangements`); Syllogisms (`reasoning.syllogisms`); Deductive Elimination (`reasoning.deductive_elimination`); Constraint Satisfaction (`reasoning.constraint_satisfaction`); Analytical Reasoning (`reasoning.analytical_reasoning`); Data Sufficiency (`reasoning.data_sufficiency`); Clocks & Calendars (`reasoning.clocks_calendars`); Puzzles (`reasoning.puzzles`); Logical Deductions (`reasoning.logical_deductions`); Input-Output Reasoning (`reasoning.input_output`).
- **A–Z coverage**: Visual Reasoning (`reasoning.visual_reasoning`); Logical Puzzles (`reasoning.logical_puzzles`); Nonverbal Reasoning (`reasoning.nonverbal_reasoning`).

### Verbal

- **Foundations**: Grammar and Sentence Construction (`verbal.grammar`); Vocabulary (`verbal.vocabulary`); Reading Comprehension (`verbal.reading_comprehension`).
- **Priority models**: Sentence Correction (`verbal.sentence_correction`); Para Jumbles (`verbal.para_jumbles`); Verbal Reasoning (`verbal.verbal_reasoning`); Business Communication (`verbal.business_communication`); Email Etiquette (`verbal.email_etiquette`).

### Sql

- **Foundations**: SQL Queries (`sql.queries`); SELECT & Projection (`sql.select_projection`); WHERE Filtering (`sql.where_filtering`); ORDER BY & Sorting (`sql.order_by_sorting`); LIMIT & Pagination (`sql.limit_pagination`).
- **Priority models**: GROUP BY & Aggregation (`sql.group_by_aggregation`); HAVING Filter (`sql.having_filter`); INNER JOIN (`sql.inner_join`); LEFT JOIN (`sql.left_join`); RIGHT JOIN (`sql.right_join`); FULL OUTER JOIN (`sql.full_outer_join`); Self JOIN (`sql.self_join`); Subqueries (`sql.subqueries`); Correlated Subqueries (`sql.correlated_subqueries`); EXISTS Clause (`sql.exists_clause`); UNION Operations (`sql.union_operations`); Constraints (Primary/Foreign) (`sql.constraints`); Normalization (1NF/2NF/3NF) (`sql.normalization`); ACID Transactions (`sql.acid_transactions`); Indexes (`sql.indexes`).
- **A–Z coverage**: Cross JOIN (`sql.cross_join`); Views (`sql.views`); Stored Procedures (`sql.stored_procedures`).

### Internet

- **Foundations**: Client-Server Interaction (`internet.client_server`); HTTP & HTTPS (`internet.http_https`); DNS (`internet.dns`); TCP/IP Stack (`internet.tcp_ip`).
- **Priority models**: REST API (`internet.rest_api`); Sockets (`internet.sockets`); SSL/TLS (`internet.ssl_tls`); Network Security Basics (`internet.network_security_basics`); CDN (`internet.cdn`).
- **A–Z coverage**: Load Balancing (`internet.load_balancing`).

### C

- **Foundations**: C variables and types (`c.variables`); C operators (`c.operators`); C conditionals (`c.conditionals`); C loops (`c.loops`); C Arrays (`c.arrays_c`); C functions (`c.functions`); Pointers & Addresses (`c.pointers`); C Strings (`c.strings_c`); Memory Addresses (`c.memory_addresses`).
- **Priority models**: Dynamic Memory Management (`c.dynamic_memory`); Structs (`c.structs`); C Preprocessor (`c.preprocessor`); C File I/O (`c.file_io_c`); C Bitwise Operations (`c.bitwise_operations_c`); C undefined behavior (`c.undefined_behavior`).
- **A–Z coverage**: C Type Casting (`c.type_casting_c`).

### Python

- **Foundations**: Python variables (`python.variables`); Python expressions (`python.expressions`); Python conditionals (`python.conditionals`); Python loops (`python.loops`); Python functions (`python.functions`); Python scope (`python.scope`); Python strings (`python.strings`); Python lists (`python.lists`); Python sets (`python.sets`); Python dictionaries (`python.dictionaries`).
- **Priority models**: Mutable vs Immutable (`python.mutable_immutable`); Object References (`python.object_references`); List Comprehensions (`python.list_comprehensions`); Python iterators (`python.iterators`); Generators (`python.generators`); Python OOP classes (`python.oop_classes`); Python inheritance (`python.inheritance`); Python OOP concepts (`python.oop`).
- **A–Z coverage**: Decorators (`python.decorators`); Context Managers (`python.context_managers`); Dunder Methods (`python.dunder_methods`); Multiple Inheritance (`python.multiple_inheritance`); Python Garbage Collection (`python.garbage_collection`); GIL (`python.gil`); Pip Modules (`python.pip_modules`); Virtual Environments (`python.virtual_environments`); Python comparisons (`python.comparisons`); Python boolean logic (`python.boolean`); Python branching (`python.branching`); Python while loops (`python.while`); Python for loops (`python.for_loops`); Python nested loops (`python.nested_loops`); Python loop control (`python.loop_control`); Python arrays (`python.arrays`); Python return values (`python.return_values`); Python composition (`python.composition`); Python data organization (`python.data_organization`); Python collections (`python.collections`); Python recursion (`python.recursion`); Python debugging (`python.debugging`).

### Aptitude

- **Foundations**: Divisibility Rules (`aptitude.divisibility_rules`); Prime Factorization (`aptitude.prime_factorization`); Number Systems (`aptitude.number_systems`); HCF & LCM (`aptitude.hcf_lcm`); Fractions & Decimals (`aptitude.fractions_decimals`); Simplification (`aptitude.simplification`); Percentage Fundamentals (`aptitude.percentage_fundamentals`); Ratio and Proportion (`aptitude.ratio_proportion`); Averages (`aptitude.averages`).
- **Priority models**: Successive Percentage (`aptitude.successive_percentage`); Profit & Loss (`aptitude.profit_loss`); Marked Price & Discounts (`aptitude.marked_price_discounts`); Simple Interest (`aptitude.simple_interest`); Compound Interest (`aptitude.compound_interest`); Work-Rate Relationships (`aptitude.work_rate`); Combined Work (`aptitude.combined_work`); Time and Work (`aptitude.time_work`); Pipes & Cisterns (`aptitude.pipes_cisterns`); Speed, Time and Distance (`aptitude.speed_time_distance`); Relative Speed (`aptitude.relative_speed`); Trains, Boats & Streams (`aptitude.trains_boats_streams`); Problems on Ages (`aptitude.ages`); Mixtures & Alligation (`aptitude.mixtures_alligation`); Data Interpretation (`aptitude.data_interpretation`); Permutations & Combinations (`aptitude.permutations_combinations`); Probability (`aptitude.probability`); Algebra (`aptitude.algebra`); Geometry & Mensuration (`aptitude.geometry_mensuration`).
- **A–Z coverage**: Quantitative Ability (`aptitude.quantitative`); Geometry (`aptitude.geometry`); Mensuration (`aptitude.mensuration`).

### Pseudocode

- **Foundations**: Pseudocode Arithmetic Expressions (`pseudocode.arithmetic_expressions`); Pseudocode Comparisons and Conditions (`pseudocode.comparisons_conditions`); Pseudocode Iteration (`pseudocode.iteration`); Execution Tracing (`pseudocode.tracing`); Pseudocode Functions (`pseudocode.functions`); Pseudocode Strings (`pseudocode.strings`); Pseudocode Arrays (`pseudocode.arrays`); Pseudocode Boolean Logic (`pseudocode.boolean_logic`); Conditional Execution (`pseudocode.conditional_execution`); Pseudocode Nested Conditions (`pseudocode.nested_conditions`); Pseudocode Variables and State (`pseudocode.variables_state`); Pseudocode Dry Running (`pseudocode.dry_running`).
- **Priority models**: State Tracing (`pseudocode.state_tracing`); Accumulator Patterns (`pseudocode.accumulator_patterns`); Counter Patterns (`pseudocode.counter_patterns`); Nested Iteration (`pseudocode.nested_iteration`); Recursive Execution (`pseudocode.recursive_execution`); Scope & Parameter Behavior (`pseudocode.scope_parameter_behavior`); Boundary & Termination Analysis (`pseudocode.boundary_termination`); Off-by-One Detection (`pseudocode.off_by_one_detection`); Pseudocode Output Prediction (`pseudocode.output_prediction`); Pseudocode Bug Identification (`pseudocode.bug_identification`).
- **A–Z coverage**: Operator Precedence (`pseudocode.operator_precedence`); Invariant Identification (`pseudocode.invariant_identification`); Dry Run Techniques (`pseudocode.dry_run_techniques`); Pseudocode Nested Loops (`pseudocode.nested_loops`); Pseudocode Recursion (`pseudocode.recursion`); Pseudocode Bitwise Operations (`pseudocode.bitwise`); Pseudocode Algorithm Correctness (`pseudocode.algorithm_correctness`); Pseudocode Complexity Analysis (`pseudocode.complexity`).

### Dsa

- **Foundations**: Hashing (`dsa.hashing`); Time and Space Complexity (`dsa.complexity`); Big O Notation (`dsa.big_o`); Recursion (`dsa.recursion`); Strings (`dsa.strings`); Arrays (`dsa.arrays`); Linear Search (`dsa.linear_search`); Basic Sorting (Bubble, Selection, Insertion) (`dsa.sorting_basic`).
- **Priority models**: Frequency Counting (`dsa.frequency_counting`); Prefix Sum (`dsa.prefix_sum`); Difference Array (`dsa.difference_array`); Two Pointers (`dsa.two_pointers`); Sliding Window (`dsa.sliding_window`); Fixed Sliding Window (`dsa.fixed_sliding_window`); Variable Sliding Window (`dsa.variable_sliding_window`); Binary Search (`dsa.binary_search`); Boundary Search (`dsa.boundary_search`); Efficient Sorting (Merge, Quick) (`dsa.sorting_efficient`); Linked List (`dsa.linked_list`); Monotonic Stack (`dsa.monotonic_stack`); Trees (`dsa.trees`); Heaps / Priority Queue (`dsa.heap`); Union-Find (`dsa.union_find`); Greedy (`dsa.greedy`); Backtracking (`dsa.backtracking`); Graphs (`dsa.graph`); Breadth-First Search (`dsa.bfs`); Depth-First Search (`dsa.dfs`); Singly Linked List (`dsa.linked_list_singly`); Stack / Monotonic Stack (`dsa.stack`); Queue (`dsa.queue`); Deque (`dsa.deque`); Binary Tree (`dsa.binary_tree`); Binary Search Trees (`dsa.bst`); Graph Traversal (BFS/DFS) (`dsa.graph_traversal`); Shortest Path Algorithms (`dsa.shortest_path`); Topological Sort (`dsa.topological_sort`); Loop Invariants (`dsa.invariants`); Dynamic Programming (`dsa.dp`).
- **A–Z coverage**: Tries (`dsa.tries`); Math & Geometry (`dsa.math_geometry`); Bit Manipulation (`dsa.bit_manipulation`); Sorting (`dsa.sorting`); Searching (`dsa.searching`); Heap-Based Selection (`dsa.heap_selection`); Segment Tree (`dsa.segment_tree`); Fenwick Tree (`dsa.fenwick_tree`); String Hashing (`dsa.string_hashing`); Doubly Linked List (`dsa.linked_list_doubly`); Circular Linked List (`dsa.linked_list_circular`); Binary Heap (`dsa.binary_heap`); Mathematical Algorithms (`dsa.mathematical`); Mixed and Unfamiliar Problems (`dsa.mixed_problems`).

### Java

- **Foundations**: Java strings (`java.strings`); Java arrays (`java.arrays`); Java Classes & Objects (`java.classes_objects_java`); static Keyword (`java.static_keyword`); Access Modifiers (`java.access_modifiers`); Java Inheritance (`java.inheritance_java`); JVM Architecture (`java.jvm_architecture`); JRE vs JDK (`java.jre_jdk`); Bytecode (`java.bytecode`).
- **Priority models**: Java Interfaces (`java.interfaces`); Abstract Classes (`java.abstract_classes`); Method Overloading (`java.method_overloading`); Method Overriding (`java.method_overriding`); Java Exception Handling (`java.exception_handling_java`); Java Collections Framework (`java.collections_framework`); Streams & Lambda (`java.streams_lambda`); Multithreading (`java.multithreading`); Java packages (`java.packages`); final Keyword (`java.final_keyword`).
- **A–Z coverage**: Java Garbage Collection (`java.garbage_collection_java`).

### Cpp

- **Foundations**: Classes & Objects (`cpp.classes_objects`); Encapsulation (`cpp.encapsulation`); Constructors & Destructors (`cpp.constructors_destructors`); Inheritance (`cpp.inheritance`); Polymorphism (`cpp.polymorphism`).
- **Priority models**: STL Containers (`cpp.stl_containers`); STL Algorithms (`cpp.stl_algorithms`); Templates (`cpp.templates`); Operator Overloading (`cpp.operator_overloading`); C++ Exception Handling (`cpp.exception_handling_cpp`); Object Lifetime (`cpp.object_lifetime`); Move Semantics (`cpp.move_semantics`); Smart Pointers (`cpp.smart_pointers`).
- **A–Z coverage**: Namespaces (`cpp.namespaces`).
