"""Authored C++ dispatch lab regressions; no real C++ interpreter claim."""
import json

import pytest

from app.scripts.audit_learning_release import PACKAGE_DIR
from app.services.lesson_runtime import get_simulation_engine


@pytest.mark.parametrize("module_id", [
    "cpp.classes.polymorphism.01",
    "cpp.polymorphism.01",
    "cpp.polymorphism.virtual.01",
])
def test_authored_shape_dispatch_uses_static_and_dynamic_types(module_id):
    package = json.loads((PACKAGE_DIR / f"{module_id}.json").read_text(encoding="utf-8"))
    engine = get_simulation_engine("cpp_polymorphism_v1")
    for activity in package["activities"]:
        if activity.get("simulation_engine_id") != "cpp_polymorphism_v1":
            continue
        state = engine.initialize(activity["parameters"], seed=42)
        assert not engine.completion_condition(state)
        circle = engine.transition(state, "call_method", {"reference_name": "s1", "method_name": "area"})
        assert circle["last_call"]["resolved_in"] == "Circle"
        assert circle["last_call"]["static_type"] == "Shape"
        assert circle["last_call"]["virtual"] is True
        name = engine.transition(state, "call_method", {"reference_name": "s1", "method_name": "name"})
        assert name["last_call"]["resolved_in"] == "Shape"
        assert name["last_call"]["virtual"] is False
        rebound = engine.transition(state, "bind_reference", {"reference_name": "s1", "object_id": "o2"})
        square = engine.transition(rebound, "call_virtual", {"reference_name": "s1", "method_name": "area"})
        assert square["last_call"]["resolved_in"] == "Square"
        assert engine.completion_condition(square)
        assert engine.transition(rebound, "reset", {})["references"] == state["references"]
        assert state["last_call"] is None
        with pytest.raises(ValueError):
            engine.transition(state, "call_non_virtual", {"reference_name": "s1", "method_name": "area"})
        with pytest.raises(ValueError):
            engine.transition(state, "call_method", {"reference_name": "s1", "object_id": "o2", "method_name": "area"})


def test_authored_ownership_lab_uses_name_keyed_method_descriptor():
    package = json.loads((PACKAGE_DIR / "cpp.references.ownership.vertical.01.json").read_text(encoding="utf-8"))
    engine = get_simulation_engine("cpp_polymorphism_v1")
    activity = next(item for item in package["activities"] if item["id"] == "interactive_lab")
    state = engine.initialize(activity["parameters"], seed=42)
    result = engine.transition(state, "call_virtual", {"object_id": "obj2", "method_name": "identify"})
    assert result["last_call"]["resolved_in"] == "Derived"
    result = engine.transition(state, "call_virtual", {"object_id": "obj1", "method_name": "identify"})
    assert result["last_call"]["resolved_in"] == "Base"


def test_cpp_static_visibility_and_cycle_rejection():
    engine = get_simulation_engine("cpp_polymorphism_v1")
    params = {"classes": [
        {"name": "Base", "virtual_methods": [{"name": "f"}], "non_virtual_methods": [{"name": "n"}]},
        {"name": "Derived", "base": "Base", "virtual_methods": [{"name": "derived_only"}],
         "non_virtual_methods": [{"name": "f"}, {"name": "n"}]},
    ], "objects": [{"id": "o", "static_type": "Base", "dynamic_type": "Derived"}]}
    state = engine.initialize(params, seed=42)
    assert engine.transition(state, "call_method", {"object_id": "o", "method_name": "f"})["last_call"]["resolved_in"] == "Derived"
    assert engine.transition(state, "call_method", {"object_id": "o", "method_name": "n"})["last_call"]["resolved_in"] == "Base"
    with pytest.raises(ValueError, match="static type"):
        engine.transition(state, "call_method", {"object_id": "o", "method_name": "derived_only"})
    params["classes"][0]["base"] = "Derived"
    with pytest.raises(ValueError, match="inheritance"):
        engine.initialize(params, seed=42)


def test_route_accepts_cpp_dispatch_inputs():
    from app.routes.lesson_runtime import InteractRequest
    payload = InteractRequest(action="call_method", object_id="o", method_name="f", reference_name="ref")
    assert payload.model_dump(exclude={"action", "step_id"}, exclude_none=True) == {
        "object_id": "o", "method_name": "f", "reference_name": "ref",
    }
