// Exact curriculum identities for optional formative reasoning workspaces.
import type {ReasoningMode} from "./reasoningWorkspaceModel";
export type ReasoningBinding={planningId:string;skillId:string;version:string;domain:string;mode:ReasoningMode};
export const reasoningBindings:Readonly<Record<string,ReasoningBinding>>={
  "kinetic.pseudo.expressions.01.v2": {
    "planningId": "plan.pseudocode.001",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.02.v2": {
    "planningId": "plan.pseudocode.002",
    "skillId": "pseudocode.operator_precedence",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.03.v2": {
    "planningId": "plan.pseudocode.003",
    "skillId": "pseudocode.operator_precedence",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.05.v2": {
    "planningId": "plan.pseudocode.005",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.07.v2": {
    "planningId": "expand.pseudo.expressions.07",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.08.v2": {
    "planningId": "expand.pseudo.expressions.08",
    "skillId": "pseudocode.operator_precedence",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.09.v2": {
    "planningId": "expand.pseudo.expressions.09",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.expressions.10.v2": {
    "planningId": "expand.pseudo.expressions.10",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.01.v2": {
    "planningId": "plan.pseudocode.006",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.02.v2": {
    "planningId": "plan.pseudocode.007",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.03.v2": {
    "planningId": "expand.pseudo.decisions.03",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.04.v2": {
    "planningId": "expand.pseudo.decisions.04",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.05.v2": {
    "planningId": "expand.pseudo.decisions.05",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.06.v2": {
    "planningId": "expand.pseudo.decisions.06",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.07.v2": {
    "planningId": "expand.pseudo.decisions.07",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.08.v2": {
    "planningId": "expand.pseudo.decisions.08",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.09.v2": {
    "planningId": "expand.pseudo.decisions.09",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.decisions.10.v2": {
    "planningId": "expand.pseudo.decisions.10",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.01.v2": {
    "planningId": "plan.pseudocode.008",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.02.v2": {
    "planningId": "plan.pseudocode.009",
    "skillId": "pseudocode.boundary_termination",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.04.v2": {
    "planningId": "plan.pseudocode.011",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.05.v2": {
    "planningId": "plan.pseudocode.012",
    "skillId": "pseudocode.counter_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.06.v2": {
    "planningId": "plan.pseudocode.013",
    "skillId": "pseudocode.accumulator_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.07.v2": {
    "planningId": "expand.pseudo.iteration.07",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.09.v2": {
    "planningId": "expand.pseudo.iteration.09",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.iteration.10.v2": {
    "planningId": "expand.pseudo.iteration.10",
    "skillId": "pseudocode.boundary_termination",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.collections.01.v2": {
    "planningId": "plan.pseudocode.014",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.02.v2": {
    "planningId": "plan.pseudocode.015",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.03.v2": {
    "planningId": "expand.pseudo.collections.03",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.04.v2": {
    "planningId": "expand.pseudo.collections.04",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.05.v2": {
    "planningId": "expand.pseudo.collections.05",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.06.v2": {
    "planningId": "expand.pseudo.collections.06",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.07.v2": {
    "planningId": "expand.pseudo.collections.07",
    "skillId": "pseudocode.counter_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.08.v2": {
    "planningId": "expand.pseudo.collections.08",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.09.v2": {
    "planningId": "expand.pseudo.collections.09",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.collections.10.v2": {
    "planningId": "expand.pseudo.collections.10",
    "skillId": "pseudocode.accumulator_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "collection"
  },
  "kinetic.pseudo.calls.01.v2": {
    "planningId": "plan.pseudocode.016",
    "skillId": "pseudocode.scope_parameter_behavior",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.02.v2": {
    "planningId": "plan.pseudocode.017",
    "skillId": "pseudocode.recursive_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.03.v2": {
    "planningId": "expand.pseudo.calls.03",
    "skillId": "pseudocode.scope_parameter_behavior",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.04.v2": {
    "planningId": "expand.pseudo.calls.04",
    "skillId": "pseudocode.scope_parameter_behavior",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.05.v2": {
    "planningId": "expand.pseudo.calls.05",
    "skillId": "pseudocode.scope_parameter_behavior",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.06.v2": {
    "planningId": "expand.pseudo.calls.06",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.07.v2": {
    "planningId": "expand.pseudo.calls.07",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.08.v2": {
    "planningId": "expand.pseudo.calls.08",
    "skillId": "pseudocode.recursive_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.calls.10.v2": {
    "planningId": "expand.pseudo.calls.10",
    "skillId": "pseudocode.recursive_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "call"
  },
  "kinetic.pseudo.bits.02.v2": {
    "planningId": "expand.pseudo.bits.02",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.03.v2": {
    "planningId": "expand.pseudo.bits.03",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.04.v2": {
    "planningId": "expand.pseudo.bits.04",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.05.v2": {
    "planningId": "expand.pseudo.bits.05",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.06.v2": {
    "planningId": "expand.pseudo.bits.06",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.07.v2": {
    "planningId": "expand.pseudo.bits.07",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.08.v2": {
    "planningId": "expand.pseudo.bits.08",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.09.v2": {
    "planningId": "expand.pseudo.bits.09",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.bits.10.v2": {
    "planningId": "expand.pseudo.bits.10",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "bits"
  },
  "kinetic.pseudo.analysis.01.v2": {
    "planningId": "plan.pseudocode.019",
    "skillId": "pseudocode.dry_run_techniques",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.02.v2": {
    "planningId": "plan.pseudocode.020",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.03.v2": {
    "planningId": "plan.pseudocode.021",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.04.v2": {
    "planningId": "plan.pseudocode.022",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.05.v2": {
    "planningId": "expand.pseudo.analysis.05",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.06.v2": {
    "planningId": "expand.pseudo.analysis.06",
    "skillId": "pseudocode.invariant_identification",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.07.v2": {
    "planningId": "expand.pseudo.analysis.07",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.08.v2": {
    "planningId": "expand.pseudo.analysis.08",
    "skillId": "pseudocode.nested_iteration",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.09.v2": {
    "planningId": "expand.pseudo.analysis.09",
    "skillId": "pseudocode.boundary_termination",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.analysis.10.v2": {
    "planningId": "expand.pseudo.analysis.10",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.mixed.01.v2": {
    "planningId": "expand.pseudo.mixed.01",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.02.v2": {
    "planningId": "expand.pseudo.mixed.02",
    "skillId": "pseudocode.counter_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.03.v2": {
    "planningId": "expand.pseudo.mixed.03",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.04.v2": {
    "planningId": "expand.pseudo.mixed.04",
    "skillId": "pseudocode.accumulator_patterns",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.05.v2": {
    "planningId": "expand.pseudo.mixed.05",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.06.v2": {
    "planningId": "expand.pseudo.mixed.06",
    "skillId": "pseudocode.boundary_termination",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.07.v2": {
    "planningId": "expand.pseudo.mixed.07",
    "skillId": "pseudocode.scope_parameter_behavior",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.08.v2": {
    "planningId": "expand.pseudo.mixed.08",
    "skillId": "pseudocode.recursive_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.09.v2": {
    "planningId": "expand.pseudo.mixed.09",
    "skillId": "pseudocode.conditional_execution",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.mixed.10.v2": {
    "planningId": "expand.pseudo.mixed.10",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "trace"
  },
  "kinetic.pseudo.independent.01.v2": {
    "planningId": "expand.pseudo.independent.01",
    "skillId": "pseudocode.dry_run_techniques",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.02.v2": {
    "planningId": "expand.pseudo.independent.02",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.03.v2": {
    "planningId": "expand.pseudo.independent.03",
    "skillId": "pseudocode.invariant_identification",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.04.v2": {
    "planningId": "expand.pseudo.independent.04",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.05.v2": {
    "planningId": "expand.pseudo.independent.05",
    "skillId": "pseudocode.boundary_termination",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.06.v2": {
    "planningId": "expand.pseudo.independent.06",
    "skillId": "pseudocode.tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.07.v2": {
    "planningId": "expand.pseudo.independent.07",
    "skillId": "pseudocode.state_tracing",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.08.v2": {
    "planningId": "expand.pseudo.independent.08",
    "skillId": "pseudocode.invariant_identification",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.09.v2": {
    "planningId": "expand.pseudo.independent.09",
    "skillId": "pseudocode.operator_precedence",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.pseudo.independent.10.v2": {
    "planningId": "expand.pseudo.independent.10",
    "skillId": "pseudocode.dry_run_techniques",
    "version": "1.0.0",
    "domain": "pseudocode",
    "mode": "verify"
  },
  "kinetic.ct.specify.01.v2": {
    "planningId": "plan.ct.001",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.02.v2": {
    "planningId": "plan.ct.002",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.03.v2": {
    "planningId": "plan.ct.003",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.04.v2": {
    "planningId": "expand.ct.specify.04",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.05.v2": {
    "planningId": "expand.ct.specify.05",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.06.v2": {
    "planningId": "expand.ct.specify.06",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.07.v2": {
    "planningId": "expand.ct.specify.07",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.08.v2": {
    "planningId": "expand.ct.specify.08",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.09.v2": {
    "planningId": "expand.ct.specify.09",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.specify.10.v2": {
    "planningId": "expand.ct.specify.10",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "contract"
  },
  "kinetic.ct.decompose.02.v2": {
    "planningId": "plan.ct.005",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.03.v2": {
    "planningId": "expand.ct.decompose.03",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.04.v2": {
    "planningId": "expand.ct.decompose.04",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.05.v2": {
    "planningId": "expand.ct.decompose.05",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.06.v2": {
    "planningId": "expand.ct.decompose.06",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.07.v2": {
    "planningId": "expand.ct.decompose.07",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.08.v2": {
    "planningId": "expand.ct.decompose.08",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.09.v2": {
    "planningId": "expand.ct.decompose.09",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.decompose.10.v2": {
    "planningId": "expand.ct.decompose.10",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "decompose"
  },
  "kinetic.ct.recognize.01.v2": {
    "planningId": "plan.ct.006",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.02.v2": {
    "planningId": "expand.ct.recognize.02",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.03.v2": {
    "planningId": "expand.ct.recognize.03",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.04.v2": {
    "planningId": "expand.ct.recognize.04",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.05.v2": {
    "planningId": "expand.ct.recognize.05",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.07.v2": {
    "planningId": "expand.ct.recognize.07",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.09.v2": {
    "planningId": "expand.ct.recognize.09",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.recognize.10.v2": {
    "planningId": "expand.ct.recognize.10",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "pattern"
  },
  "kinetic.ct.construct.01.v2": {
    "planningId": "plan.ct.007",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.02.v2": {
    "planningId": "plan.ct.024",
    "skillId": "computational_thinking.flowcharts",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.03.v2": {
    "planningId": "expand.ct.construct.03",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.04.v2": {
    "planningId": "expand.ct.construct.04",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.05.v2": {
    "planningId": "expand.ct.construct.05",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.07.v2": {
    "planningId": "expand.ct.construct.07",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.08.v2": {
    "planningId": "expand.ct.construct.08",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.09.v2": {
    "planningId": "expand.ct.construct.09",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.construct.10.v2": {
    "planningId": "expand.ct.construct.10",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "plan"
  },
  "kinetic.ct.justify.02.v2": {
    "planningId": "plan.ct.031",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.03.v2": {
    "planningId": "expand.ct.justify.03",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.04.v2": {
    "planningId": "expand.ct.justify.04",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.05.v2": {
    "planningId": "expand.ct.justify.05",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.06.v2": {
    "planningId": "expand.ct.justify.06",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.07.v2": {
    "planningId": "expand.ct.justify.07",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.08.v2": {
    "planningId": "expand.ct.justify.08",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.09.v2": {
    "planningId": "expand.ct.justify.09",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.justify.10.v2": {
    "planningId": "expand.ct.justify.10",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "proof"
  },
  "kinetic.ct.measure.01.v2": {
    "planningId": "plan.ct.034",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.02.v2": {
    "planningId": "expand.ct.measure.02",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.03.v2": {
    "planningId": "expand.ct.measure.03",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.04.v2": {
    "planningId": "expand.ct.measure.04",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.05.v2": {
    "planningId": "expand.ct.measure.05",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.06.v2": {
    "planningId": "expand.ct.measure.06",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.07.v2": {
    "planningId": "expand.ct.measure.07",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.08.v2": {
    "planningId": "expand.ct.measure.08",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.09.v2": {
    "planningId": "expand.ct.measure.09",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.measure.10.v2": {
    "planningId": "expand.ct.measure.10",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "cost"
  },
  "kinetic.ct.test.01.v2": {
    "planningId": "expand.ct.test.01",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.02.v2": {
    "planningId": "expand.ct.test.02",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.03.v2": {
    "planningId": "expand.ct.test.03",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.04.v2": {
    "planningId": "expand.ct.test.04",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.05.v2": {
    "planningId": "expand.ct.test.05",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.06.v2": {
    "planningId": "expand.ct.test.06",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.07.v2": {
    "planningId": "expand.ct.test.07",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.08.v2": {
    "planningId": "expand.ct.test.08",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.09.v2": {
    "planningId": "expand.ct.test.09",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.test.10.v2": {
    "planningId": "expand.ct.test.10",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "verify"
  },
  "kinetic.ct.transfer.01.v2": {
    "planningId": "expand.ct.transfer.01",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.02.v2": {
    "planningId": "expand.ct.transfer.02",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.03.v2": {
    "planningId": "expand.ct.transfer.03",
    "skillId": "computational_thinking.abstraction",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.04.v2": {
    "planningId": "expand.ct.transfer.04",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.05.v2": {
    "planningId": "expand.ct.transfer.05",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.06.v2": {
    "planningId": "expand.ct.transfer.06",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.07.v2": {
    "planningId": "expand.ct.transfer.07",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.08.v2": {
    "planningId": "expand.ct.transfer.08",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.09.v2": {
    "planningId": "expand.ct.transfer.09",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.transfer.10.v2": {
    "planningId": "expand.ct.transfer.10",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "transfer"
  },
  "kinetic.ct.communicate.01.v2": {
    "planningId": "expand.ct.communicate.01",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.02.v2": {
    "planningId": "expand.ct.communicate.02",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.03.v2": {
    "planningId": "expand.ct.communicate.03",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.04.v2": {
    "planningId": "expand.ct.communicate.04",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.05.v2": {
    "planningId": "expand.ct.communicate.05",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.06.v2": {
    "planningId": "expand.ct.communicate.06",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.07.v2": {
    "planningId": "expand.ct.communicate.07",
    "skillId": "computational_thinking.complexity_awareness",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.08.v2": {
    "planningId": "expand.ct.communicate.08",
    "skillId": "computational_thinking.problem_decomposition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.09.v2": {
    "planningId": "expand.ct.communicate.09",
    "skillId": "computational_thinking.debugging_approach",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.ct.communicate.10.v2": {
    "planningId": "expand.ct.communicate.10",
    "skillId": "computational_thinking.pattern_recognition",
    "version": "1.0.0",
    "domain": "ct",
    "mode": "explain"
  },
  "kinetic.c.002.v2": {
    "planningId": "plan.c.002",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.003.v2": {
    "planningId": "plan.c.003",
    "skillId": "coding.return_values",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.toolchain.01.v2": {
    "planningId": "expand.c.toolchain.01",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.toolchain.02.v2": {
    "planningId": "expand.c.toolchain.02",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.toolchain.03.v2": {
    "planningId": "expand.c.toolchain.03",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.toolchain.04.v2": {
    "planningId": "expand.c.toolchain.04",
    "skillId": "coding.return_values",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.004.v2": {
    "planningId": "plan.c.004",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.006.v2": {
    "planningId": "plan.c.006",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.007.v2": {
    "planningId": "plan.c.007",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.008.v2": {
    "planningId": "plan.c.008",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.01.v2": {
    "planningId": "expand.c.types.01",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.02.v2": {
    "planningId": "expand.c.types.02",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.03.v2": {
    "planningId": "expand.c.types.03",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.04.v2": {
    "planningId": "expand.c.types.04",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.05.v2": {
    "planningId": "expand.c.types.05",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.types.06.v2": {
    "planningId": "expand.c.types.06",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.009.v2": {
    "planningId": "plan.c.009",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.010.v2": {
    "planningId": "plan.c.010",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.io.01.v2": {
    "planningId": "expand.c.io.01",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.io.02.v2": {
    "planningId": "expand.c.io.02",
    "skillId": "c.file_io_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.io.03.v2": {
    "planningId": "expand.c.io.03",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.io.04.v2": {
    "planningId": "expand.c.io.04",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.011.v2": {
    "planningId": "plan.c.011",
    "skillId": "coding.conditions",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.012.v2": {
    "planningId": "plan.c.012",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.013.v2": {
    "planningId": "plan.c.013",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.014.v2": {
    "planningId": "plan.c.014",
    "skillId": "coding.while",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.015.v2": {
    "planningId": "plan.c.015",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.016.v2": {
    "planningId": "plan.c.016",
    "skillId": "coding.loop_control",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.control.01.v2": {
    "planningId": "expand.c.control.01",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.control.02.v2": {
    "planningId": "expand.c.control.02",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.control.03.v2": {
    "planningId": "expand.c.control.03",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.control.04.v2": {
    "planningId": "expand.c.control.04",
    "skillId": "coding.nested_loops",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.control.05.v2": {
    "planningId": "expand.c.control.05",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.017.v2": {
    "planningId": "plan.c.017",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.018.v2": {
    "planningId": "plan.c.018",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.019.v2": {
    "planningId": "plan.c.019",
    "skillId": "coding.recursion",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.020.v2": {
    "planningId": "plan.c.020",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.021.v2": {
    "planningId": "plan.c.021",
    "skillId": "coding.memory_model",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.functions.01.v2": {
    "planningId": "expand.c.functions.01",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "c",
    "mode": "call"
  },
  "kinetic.c.functions.02.v2": {
    "planningId": "expand.c.functions.02",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "call"
  },
  "kinetic.c.functions.03.v2": {
    "planningId": "expand.c.functions.03",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "c",
    "mode": "call"
  },
  "kinetic.c.functions.04.v2": {
    "planningId": "expand.c.functions.04",
    "skillId": "coding.recursion",
    "version": "1.0.0",
    "domain": "c",
    "mode": "call"
  },
  "kinetic.c.022.v2": {
    "planningId": "plan.c.022",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.023.v2": {
    "planningId": "plan.c.023",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.024.v2": {
    "planningId": "plan.c.024",
    "skillId": "c.strings_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.arrays.01.v2": {
    "planningId": "expand.c.arrays.01",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.arrays.02.v2": {
    "planningId": "expand.c.arrays.02",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.arrays.03.v2": {
    "planningId": "expand.c.arrays.03",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.arrays.05.v2": {
    "planningId": "expand.c.arrays.05",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.arrays.06.v2": {
    "planningId": "expand.c.arrays.06",
    "skillId": "c.strings_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.arrays.07.v2": {
    "planningId": "expand.c.arrays.07",
    "skillId": "c.strings_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.026.v2": {
    "planningId": "plan.c.026",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.028.v2": {
    "planningId": "plan.c.028",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.029.v2": {
    "planningId": "plan.c.029",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.030.v2": {
    "planningId": "plan.c.030",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.032.v2": {
    "planningId": "plan.c.032",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.033.v2": {
    "planningId": "plan.c.033",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "trace"
  },
  "kinetic.c.pointers.01.v2": {
    "planningId": "expand.c.pointers.01",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.pointers.02.v2": {
    "planningId": "expand.c.pointers.02",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.pointers.03.v2": {
    "planningId": "expand.c.pointers.03",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.pointers.04.v2": {
    "planningId": "expand.c.pointers.04",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.pointers.05.v2": {
    "planningId": "expand.c.pointers.05",
    "skillId": "c.pointers",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.034.v2": {
    "planningId": "plan.c.034",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.035.v2": {
    "planningId": "plan.c.035",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.036.v2": {
    "planningId": "plan.c.036",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.037.v2": {
    "planningId": "plan.c.037",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.038.v2": {
    "planningId": "plan.c.038",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.objects.01.v2": {
    "planningId": "expand.c.objects.01",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.objects.02.v2": {
    "planningId": "expand.c.objects.02",
    "skillId": "c.structs",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.objects.03.v2": {
    "planningId": "expand.c.objects.03",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.039.v2": {
    "planningId": "plan.c.039",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.040.v2": {
    "planningId": "plan.c.040",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.042.v2": {
    "planningId": "plan.c.042",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.043.v2": {
    "planningId": "plan.c.043",
    "skillId": "coding.memory_model",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.044.v2": {
    "planningId": "plan.c.044",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.045.v2": {
    "planningId": "plan.c.045",
    "skillId": "c.arrays_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.memory.01.v2": {
    "planningId": "expand.c.memory.01",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.memory.02.v2": {
    "planningId": "expand.c.memory.02",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.memory.03.v2": {
    "planningId": "expand.c.memory.03",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.memory.04.v2": {
    "planningId": "expand.c.memory.04",
    "skillId": "c.dynamic_memory",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.046.v2": {
    "planningId": "plan.c.046",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.047.v2": {
    "planningId": "plan.c.047",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.049.v2": {
    "planningId": "plan.c.049",
    "skillId": "c.file_io_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.050.v2": {
    "planningId": "plan.c.050",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.051.v2": {
    "planningId": "plan.c.051",
    "skillId": "c.bitwise_operations_c",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.052.v2": {
    "planningId": "plan.c.052",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.053.v2": {
    "planningId": "plan.c.053",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.055.v2": {
    "planningId": "plan.c.055",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.056.v2": {
    "planningId": "plan.c.056",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "domain": "c",
    "mode": "memory"
  },
  "kinetic.c.testing.01.v2": {
    "planningId": "expand.c.testing.01",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.c.testing.02.v2": {
    "planningId": "expand.c.testing.02",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "c",
    "mode": "verify"
  },
  "kinetic.dsa.pattern.linked-list.01.v3": {
    "planningId": "expand.pattern.linked-list.01",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.02.v3": {
    "planningId": "expand.pattern.linked-list.02",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.03.v3": {
    "planningId": "expand.pattern.linked-list.03",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.04.v3": {
    "planningId": "expand.pattern.linked-list.04",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.05.v3": {
    "planningId": "expand.pattern.linked-list.05",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.06.v3": {
    "planningId": "expand.pattern.linked-list.06",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.07.v3": {
    "planningId": "expand.pattern.linked-list.07",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.08.v3": {
    "planningId": "expand.pattern.linked-list.08",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.09.v3": {
    "planningId": "expand.pattern.linked-list.09",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.10.v3": {
    "planningId": "expand.pattern.linked-list.10",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.11.v3": {
    "planningId": "expand.pattern.linked-list.11",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.12.v3": {
    "planningId": "expand.pattern.linked-list.12",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.linked-list.13.v3": {
    "planningId": "expand.pattern.linked-list.13",
    "skillId": "dsa.linked_list",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.01.v3": {
    "planningId": "expand.pattern.queue.01",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.02.v3": {
    "planningId": "expand.pattern.queue.02",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.03.v3": {
    "planningId": "expand.pattern.queue.03",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.04.v3": {
    "planningId": "expand.pattern.queue.04",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.05.v3": {
    "planningId": "expand.pattern.queue.05",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.06.v3": {
    "planningId": "expand.pattern.queue.06",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.07.v3": {
    "planningId": "expand.pattern.queue.07",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.08.v3": {
    "planningId": "expand.pattern.queue.08",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.09.v3": {
    "planningId": "expand.pattern.queue.09",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.queue.10.v3": {
    "planningId": "expand.pattern.queue.10",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "collection"
  },
  "kinetic.dsa.pattern.prefix.01.v3": {
    "planningId": "expand.pattern.prefix.01",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.02.v3": {
    "planningId": "expand.pattern.prefix.02",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.03.v3": {
    "planningId": "expand.pattern.prefix.03",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.04.v3": {
    "planningId": "expand.pattern.prefix.04",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.05.v3": {
    "planningId": "expand.pattern.prefix.05",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.06.v3": {
    "planningId": "expand.pattern.prefix.06",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.07.v3": {
    "planningId": "expand.pattern.prefix.07",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.08.v3": {
    "planningId": "expand.pattern.prefix.08",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.09.v3": {
    "planningId": "expand.pattern.prefix.09",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.10.v3": {
    "planningId": "expand.pattern.prefix.10",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.11.v3": {
    "planningId": "expand.pattern.prefix.11",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.prefix.12.v3": {
    "planningId": "expand.pattern.prefix.12",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.scan.01.v3": {
    "planningId": "expand.pattern.scan.01",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.scan.02.v3": {
    "planningId": "expand.pattern.scan.02",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.scan.03.v3": {
    "planningId": "expand.pattern.scan.03",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.scan.04.v3": {
    "planningId": "expand.pattern.scan.04",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  },
  "kinetic.dsa.pattern.scan.05.v3": {
    "planningId": "expand.pattern.scan.05",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "domain": "dsa",
    "mode": "invariant"
  }
};
export function reasoningBindingFor(slug:string):ReasoningBinding|undefined{
 return Object.prototype.hasOwnProperty.call(reasoningBindings,slug)?reasoningBindings[slug]:undefined;
}
