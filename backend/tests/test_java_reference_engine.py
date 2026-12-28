from app.services.simulation_engines import JavaReferenceEngine


def build_engine_state():
    engine = JavaReferenceEngine()
    state = engine.initialize(
        {
            "variables": [
                {"name": "count", "type": "int", "value": 2},
                {"name": "a", "type": "Student", "object_id": "student1"},
            ],
            "objects": [
                {"id": "student1", "class": "Student", "fields": {"name": "Asha"}, "address": "0x1000"},
                {"id": "student2", "class": "Student", "fields": {"name": "Ravi"}, "address": "0x1004"},
            ],
            "references": {"a": "student1"},
        },
        7,
    )
    return engine, state


def test_java_reference_engine_distinguishes_primitives_references_and_heap():
    engine, state = build_engine_state()
    view = engine.public_view(state)

    assert view["stack"][0] == {
        "name": "count", "kind": "primitive", "type": "int", "value": 2, "address": "frame:count"
    }
    assert view["stack"][1]["kind"] == "reference"
    assert view["stack"][1]["object_id"] == "student1"
    assert view["heap"][0]["referencedBy"] == ["a"]


def test_java_reference_assignment_aliases_but_primitive_assignment_copies():
    engine, state = build_engine_state()
    state = engine.transition(state, "alias_reference", {"source": "a", "target": "b"})
    state = engine.transition(state, "assign_primitive", {"variable": "count", "value": 3})
    state = engine.transition(state, "mutate_object", {"object_id": "student1", "field": "name", "value": "Mira"})
    view = engine.public_view(state)

    assert view["references"] == {"a": "student1", "b": "student1"}
    assert view["primitives"]["count"]["value"] == 3
    assert view["heap"][0]["fields"]["name"] == "Mira"
    assert view["heap"][0]["referencedBy"] == ["a", "b"]


def test_java_reassignment_moves_one_reference_without_mutating_old_object():
    engine, state = build_engine_state()
    state = engine.transition(state, "alias_reference", {"source": "a", "target": "b"})
    state = engine.transition(state, "reassign_reference", {"variable": "a", "object_id": "student2"})
    view = engine.public_view(state)

    assert view["references"] == {"a": "student2", "b": "student1"}
    assert view["heap"][0]["referencedBy"] == ["b"]
    assert view["heap"][1]["referencedBy"] == ["a"]


def test_java_copy_object_creates_independent_heap_identity():
    engine, state = build_engine_state()
    state = engine.transition(state, "copy_object", {"source_id": "student1", "new_id": "studentCopy", "target": "copy"})
    state = engine.transition(state, "mutate_object", {"object_id": "studentCopy", "field": "name", "value": "Riya"})
    view = engine.public_view(state)

    assert view["references"]["copy"] == "studentCopy"
    assert view["objects"]["student1"]["fields"]["name"] == "Asha"
    assert view["objects"]["studentCopy"]["fields"]["name"] == "Riya"


def test_java_reference_engine_rejects_invalid_targets_and_reset_restores_authored_state():
    engine, state = build_engine_state()
    invalid = engine.transition(state, "reassign_reference", {"variable": "a", "object_id": "missing"})
    assert invalid["error"]
    assert engine.allowed_actions(invalid) == ["reset"]

    reset = engine.transition(invalid, "reset", {})
    assert reset["error"] is None
    assert engine.public_view(reset)["references"] == {"a": "student1"}
    assert engine.public_view(reset)["primitives"]["count"]["value"] == 2


def test_java_reference_engine_reads_legacy_stack_heap_authoring_shape():
    engine = JavaReferenceEngine()
    state = engine.initialize(
        {
            "stack": [
                {"name": "count", "value": "2 (primitive)", "address": "frame:count"},
                {"name": "word", "value": "ref → 0x1000", "address": "frame:word"},
            ],
            "heap": [
                {"name": "String#1", "value": '"hi"', "address": "0x1000", "referencedBy": ["word"]}
            ],
        },
        1,
    )
    view = engine.public_view(state)
    assert view["primitives"]["count"]["value"] == 2
    assert view["references"]["word"] == "String#1"
    assert view["heap"][0]["fields"]["value"] == '"hi"'

def test_java_reference_completion_requires_a_real_state_change():
    engine, state = build_engine_state()
    assert "complete" not in engine.allowed_actions(state)
    state = engine.transition(state, "complete", {})
    assert engine.completion_condition(state) is False
    state = engine.transition(state, "alias_reference", {"source": "a", "target": "b"})
    assert "complete" in engine.allowed_actions(state)
    state = engine.transition(state, "complete", {})
    assert engine.completion_condition(state) is True


def test_java_dispatch_completion_requires_a_resolved_method():
    engine = __import__("app.services.simulation_engines", fromlist=["JavaDispatchEngine"]).JavaDispatchEngine()
    state = engine.initialize(
        {
            "classes": [
                {"name": "Animal", "methods": [{"name": "speak", "class": "Animal"}]},
                {"name": "Dog", "super": "Animal", "methods": [{"name": "speak", "class": "Dog"}]},
            ],
            "objects": [{"id": "dog1", "class": "Dog"}],
        },
        1,
    )
    assert "complete" not in engine.allowed_actions(state)
    state = engine.transition(state, "invoke_method", {"object_id": "missing", "method_name": "speak"})
    assert "complete" not in engine.allowed_actions(state)
    state = engine.transition(state, "invoke_method", {"object_id": "dog1", "method_name": "speak"})
    assert "complete" in engine.allowed_actions(state)
    state = engine.transition(state, "complete", {})
    assert engine.completion_condition(state) is True
