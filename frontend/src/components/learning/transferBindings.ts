import {expansion01TransferBindings} from "./expansion01TransferBindings";
import {batch12BTransfer} from "./batch12BBindings";
import {batch12ATransfer} from "./batch12ABindings";
import {batch11ProgrammingTransfer} from "./batch11ProgrammingBindings";
import {batch11CoreTransfer} from "./batch11CoreBindings";
import type {TransferMode} from "./transferPracticeModel";
export type TransferBinding={planningId:string;skillId:string;version:string;mode:TransferMode;domain:string};
// Identities only: the lesson service supplies the authored transfer task.
export const transferBindings:Readonly<Record<string,TransferBinding>>={
  ...batch11ProgrammingTransfer,
  ...batch11CoreTransfer,
  ...batch12ATransfer,
  ...batch12BTransfer,
  "kinetic.beginner.computer-model.01.v1": {
    "planningId": "expand.foundation.computer-model.01",
    "skillId": "cs_fundamentals.computer_architecture",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.02.v1": {
    "planningId": "expand.foundation.computer-model.02",
    "skillId": "cs_fundamentals.cpu_memory_hierarchy",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.03.v1": {
    "planningId": "expand.foundation.computer-model.03",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.04.v1": {
    "planningId": "expand.foundation.computer-model.04",
    "skillId": "cs_fundamentals.computer_architecture",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.05.v1": {
    "planningId": "expand.foundation.computer-model.05",
    "skillId": "cs_fundamentals.computer_architecture",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.06.v1": {
    "planningId": "expand.foundation.computer-model.06",
    "skillId": "cs_fundamentals.computer_architecture",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.07.v1": {
    "planningId": "expand.foundation.computer-model.07",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.computer-model.08.v1": {
    "planningId": "expand.foundation.computer-model.08",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.01.v1": {
    "planningId": "expand.foundation.state.01",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.02.v1": {
    "planningId": "expand.foundation.state.02",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.03.v1": {
    "planningId": "expand.foundation.state.03",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.04.v1": {
    "planningId": "expand.foundation.state.04",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.05.v1": {
    "planningId": "expand.foundation.state.05",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.06.v1": {
    "planningId": "expand.foundation.state.06",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.07.v1": {
    "planningId": "expand.foundation.state.07",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.08.v1": {
    "planningId": "expand.foundation.state.08",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.09.v1": {
    "planningId": "expand.foundation.state.09",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.10.v1": {
    "planningId": "expand.foundation.state.10",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.11.v1": {
    "planningId": "expand.foundation.state.11",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.12.v1": {
    "planningId": "expand.foundation.state.12",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.13.v1": {
    "planningId": "expand.foundation.state.13",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.state.14.v1": {
    "planningId": "expand.foundation.state.14",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.01.v1": {
    "planningId": "expand.foundation.expressions.01",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.02.v1": {
    "planningId": "expand.foundation.expressions.02",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.03.v1": {
    "planningId": "expand.foundation.expressions.03",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.04.v1": {
    "planningId": "expand.foundation.expressions.04",
    "skillId": "coding.comparisons",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.05.v1": {
    "planningId": "expand.foundation.expressions.05",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.06.v1": {
    "planningId": "expand.foundation.expressions.06",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.08.v1": {
    "planningId": "expand.foundation.expressions.08",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.09.v1": {
    "planningId": "expand.foundation.expressions.09",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.10.v1": {
    "planningId": "expand.foundation.expressions.10",
    "skillId": "coding.variables",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.11.v1": {
    "planningId": "expand.foundation.expressions.11",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.expressions.12.v1": {
    "planningId": "expand.foundation.expressions.12",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.01.v1": {
    "planningId": "expand.foundation.input-output.01",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.02.v1": {
    "planningId": "expand.foundation.input-output.02",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.03.v1": {
    "planningId": "expand.foundation.input-output.03",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.04.v1": {
    "planningId": "expand.foundation.input-output.04",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.05.v1": {
    "planningId": "expand.foundation.input-output.05",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.06.v1": {
    "planningId": "expand.foundation.input-output.06",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.07.v1": {
    "planningId": "expand.foundation.input-output.07",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.08.v1": {
    "planningId": "expand.foundation.input-output.08",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.09.v1": {
    "planningId": "expand.foundation.input-output.09",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.input-output.10.v1": {
    "planningId": "expand.foundation.input-output.10",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.02.v1": {
    "planningId": "expand.foundation.branching.02",
    "skillId": "coding.conditions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.03.v1": {
    "planningId": "expand.foundation.branching.03",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.04.v1": {
    "planningId": "expand.foundation.branching.04",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.05.v1": {
    "planningId": "expand.foundation.branching.05",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.06.v1": {
    "planningId": "expand.foundation.branching.06",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.08.v1": {
    "planningId": "expand.foundation.branching.08",
    "skillId": "coding.comparisons",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.09.v1": {
    "planningId": "expand.foundation.branching.09",
    "skillId": "coding.conditionals",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.10.v1": {
    "planningId": "expand.foundation.branching.10",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.branching.11.v1": {
    "planningId": "expand.foundation.branching.11",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.01.v1": {
    "planningId": "expand.foundation.loops.01",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.03.v1": {
    "planningId": "expand.foundation.loops.03",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.04.v1": {
    "planningId": "expand.foundation.loops.04",
    "skillId": "coding.while",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.05.v1": {
    "planningId": "expand.foundation.loops.05",
    "skillId": "coding.while",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.06.v1": {
    "planningId": "expand.foundation.loops.06",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.07.v1": {
    "planningId": "expand.foundation.loops.07",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.08.v1": {
    "planningId": "expand.foundation.loops.08",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.09.v1": {
    "planningId": "expand.foundation.loops.09",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.10.v1": {
    "planningId": "expand.foundation.loops.10",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.11.v1": {
    "planningId": "expand.foundation.loops.11",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.12.v1": {
    "planningId": "expand.foundation.loops.12",
    "skillId": "coding.loop_control",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.13.v1": {
    "planningId": "expand.foundation.loops.13",
    "skillId": "coding.loop_control",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.14.v1": {
    "planningId": "expand.foundation.loops.14",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.16.v1": {
    "planningId": "expand.foundation.loops.16",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.17.v1": {
    "planningId": "expand.foundation.loops.17",
    "skillId": "coding.while",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.20.v1": {
    "planningId": "expand.foundation.loops.20",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.21.v1": {
    "planningId": "expand.foundation.loops.21",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.loops.22.v1": {
    "planningId": "expand.foundation.loops.22",
    "skillId": "pseudocode.dry_run_techniques",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.01.v1": {
    "planningId": "expand.foundation.functions.01",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.02.v1": {
    "planningId": "expand.foundation.functions.02",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.04.v1": {
    "planningId": "expand.foundation.functions.04",
    "skillId": "coding.return_values",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.05.v1": {
    "planningId": "expand.foundation.functions.05",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.06.v1": {
    "planningId": "expand.foundation.functions.06",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.08.v1": {
    "planningId": "expand.foundation.functions.08",
    "skillId": "coding.composition",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.09.v1": {
    "planningId": "expand.foundation.functions.09",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.10.v1": {
    "planningId": "expand.foundation.functions.10",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.11.v1": {
    "planningId": "expand.foundation.functions.11",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.12.v1": {
    "planningId": "expand.foundation.functions.12",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.13.v1": {
    "planningId": "expand.foundation.functions.13",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.functions.14.v1": {
    "planningId": "expand.foundation.functions.14",
    "skillId": "coding.return_values",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.01.v1": {
    "planningId": "expand.foundation.collections.01",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.02.v1": {
    "planningId": "expand.foundation.collections.02",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.03.v1": {
    "planningId": "expand.foundation.collections.03",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.05.v1": {
    "planningId": "expand.foundation.collections.05",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.06.v1": {
    "planningId": "expand.foundation.collections.06",
    "skillId": "coding.memory_model",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.09.v1": {
    "planningId": "expand.foundation.collections.09",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.10.v1": {
    "planningId": "expand.foundation.collections.10",
    "skillId": "dsa.searching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.11.v1": {
    "planningId": "expand.foundation.collections.11",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.12.v1": {
    "planningId": "expand.foundation.collections.12",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.13.v1": {
    "planningId": "expand.foundation.collections.13",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.14.v1": {
    "planningId": "expand.foundation.collections.14",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.16.v1": {
    "planningId": "expand.foundation.collections.16",
    "skillId": "dsa.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.17.v1": {
    "planningId": "expand.foundation.collections.17",
    "skillId": "dsa.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.18.v1": {
    "planningId": "expand.foundation.collections.18",
    "skillId": "dsa.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.19.v1": {
    "planningId": "expand.foundation.collections.19",
    "skillId": "dsa.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.21.v1": {
    "planningId": "expand.foundation.collections.21",
    "skillId": "coding.sets",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.collections.22.v1": {
    "planningId": "expand.foundation.collections.22",
    "skillId": "coding.dictionaries",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.01.v1": {
    "planningId": "expand.foundation.debugging.01",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.02.v1": {
    "planningId": "expand.foundation.debugging.02",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.03.v1": {
    "planningId": "expand.foundation.debugging.03",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.04.v1": {
    "planningId": "expand.foundation.debugging.04",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.05.v1": {
    "planningId": "expand.foundation.debugging.05",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.06.v1": {
    "planningId": "expand.foundation.debugging.06",
    "skillId": "coding.debugging",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.07.v1": {
    "planningId": "expand.foundation.debugging.07",
    "skillId": "pseudocode.dry_run_techniques",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.08.v1": {
    "planningId": "expand.foundation.debugging.08",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.09.v1": {
    "planningId": "expand.foundation.debugging.09",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.10.v1": {
    "planningId": "expand.foundation.debugging.10",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.11.v1": {
    "planningId": "expand.foundation.debugging.11",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.13.v1": {
    "planningId": "expand.foundation.debugging.13",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.debugging.14.v1": {
    "planningId": "expand.foundation.debugging.14",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-files-and-folders.01.v3": {
    "planningId": "expand.foundation.absolute-files-and-folders.01",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-files-and-folders.02.v3": {
    "planningId": "expand.foundation.absolute-files-and-folders.02",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-files-and-folders.03.v3": {
    "planningId": "expand.foundation.absolute-files-and-folders.03",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-files-and-folders.04.v3": {
    "planningId": "expand.foundation.absolute-files-and-folders.04",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-file-operations.01.v3": {
    "planningId": "expand.foundation.absolute-file-operations.01",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-file-operations.02.v3": {
    "planningId": "expand.foundation.absolute-file-operations.02",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-file-operations.03.v3": {
    "planningId": "expand.foundation.absolute-file-operations.03",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-file-operations.04.v3": {
    "planningId": "expand.foundation.absolute-file-operations.04",
    "skillId": "coding.files",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-execution-resources.01.v3": {
    "planningId": "expand.foundation.absolute-execution-resources.01",
    "skillId": "architecture.memory_hierarchy",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-execution-resources.02.v3": {
    "planningId": "expand.foundation.absolute-execution-resources.02",
    "skillId": "architecture.memory_hierarchy",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-execution-resources.03.v3": {
    "planningId": "expand.foundation.absolute-execution-resources.03",
    "skillId": "architecture.memory_hierarchy",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-execution-resources.04.v3": {
    "planningId": "expand.foundation.absolute-execution-resources.04",
    "skillId": "architecture.memory_hierarchy",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-tools-and-runtime.01.v3": {
    "planningId": "expand.foundation.absolute-tools-and-runtime.01",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-tools-and-runtime.02.v3": {
    "planningId": "expand.foundation.absolute-tools-and-runtime.02",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-tools-and-runtime.03.v3": {
    "planningId": "expand.foundation.absolute-tools-and-runtime.03",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-tools-and-runtime.04.v3": {
    "planningId": "expand.foundation.absolute-tools-and-runtime.04",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-terminal-basics.01.v3": {
    "planningId": "expand.foundation.absolute-terminal-basics.01",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-terminal-basics.02.v3": {
    "planningId": "expand.foundation.absolute-terminal-basics.02",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-terminal-basics.03.v3": {
    "planningId": "expand.foundation.absolute-terminal-basics.03",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-terminal-basics.04.v3": {
    "planningId": "expand.foundation.absolute-terminal-basics.04",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-data-representation.01.v3": {
    "planningId": "expand.foundation.absolute-data-representation.01",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-data-representation.02.v3": {
    "planningId": "expand.foundation.absolute-data-representation.02",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-data-representation.03.v3": {
    "planningId": "expand.foundation.absolute-data-representation.03",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-data-representation.04.v3": {
    "planningId": "expand.foundation.absolute-data-representation.04",
    "skillId": "coding.types",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-structured-data-basics.01.v3": {
    "planningId": "expand.foundation.absolute-structured-data-basics.01",
    "skillId": "coding.json",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-structured-data-basics.02.v3": {
    "planningId": "expand.foundation.absolute-structured-data-basics.02",
    "skillId": "coding.json",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-structured-data-basics.03.v3": {
    "planningId": "expand.foundation.absolute-structured-data-basics.03",
    "skillId": "coding.json",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-structured-data-basics.04.v3": {
    "planningId": "expand.foundation.absolute-structured-data-basics.04",
    "skillId": "coding.json",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-web-basics.01.v3": {
    "planningId": "expand.foundation.absolute-web-basics.01",
    "skillId": "internet.client_server",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-web-basics.02.v3": {
    "planningId": "expand.foundation.absolute-web-basics.02",
    "skillId": "internet.client_server",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-web-basics.03.v3": {
    "planningId": "expand.foundation.absolute-web-basics.03",
    "skillId": "internet.client_server",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.absolute-web-basics.04.v3": {
    "planningId": "expand.foundation.absolute-web-basics.04",
    "skillId": "internet.client_server",
    "version": "1.0.0",
    "mode": "system",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-numeric-contracts.01.v3": {
    "planningId": "expand.foundation.shared-numeric-contracts.01",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-numeric-contracts.02.v3": {
    "planningId": "expand.foundation.shared-numeric-contracts.02",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-numeric-contracts.03.v3": {
    "planningId": "expand.foundation.shared-numeric-contracts.03",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-numeric-contracts.04.v3": {
    "planningId": "expand.foundation.shared-numeric-contracts.04",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-predicate-design.01.v3": {
    "planningId": "expand.foundation.shared-predicate-design.01",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-predicate-design.02.v3": {
    "planningId": "expand.foundation.shared-predicate-design.02",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-predicate-design.03.v3": {
    "planningId": "expand.foundation.shared-predicate-design.03",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-predicate-design.04.v3": {
    "planningId": "expand.foundation.shared-predicate-design.04",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-decision-contracts.01.v3": {
    "planningId": "expand.foundation.shared-decision-contracts.01",
    "skillId": "coding.branching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-decision-contracts.02.v3": {
    "planningId": "expand.foundation.shared-decision-contracts.02",
    "skillId": "coding.branching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-decision-contracts.03.v3": {
    "planningId": "expand.foundation.shared-decision-contracts.03",
    "skillId": "coding.branching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-decision-contracts.04.v3": {
    "planningId": "expand.foundation.shared-decision-contracts.04",
    "skillId": "coding.branching",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-iteration-shapes.01.v3": {
    "planningId": "expand.foundation.shared-iteration-shapes.01",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-iteration-shapes.02.v3": {
    "planningId": "expand.foundation.shared-iteration-shapes.02",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-iteration-shapes.03.v3": {
    "planningId": "expand.foundation.shared-iteration-shapes.03",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-iteration-shapes.04.v3": {
    "planningId": "expand.foundation.shared-iteration-shapes.04",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-function-contracts.01.v3": {
    "planningId": "expand.foundation.shared-function-contracts.01",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-function-contracts.02.v3": {
    "planningId": "expand.foundation.shared-function-contracts.02",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-function-contracts.03.v3": {
    "planningId": "expand.foundation.shared-function-contracts.03",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-function-contracts.04.v3": {
    "planningId": "expand.foundation.shared-function-contracts.04",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-collection-contracts.01.v3": {
    "planningId": "expand.foundation.shared-collection-contracts.01",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-collection-contracts.02.v3": {
    "planningId": "expand.foundation.shared-collection-contracts.02",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-collection-contracts.03.v3": {
    "planningId": "expand.foundation.shared-collection-contracts.03",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-collection-contracts.04.v3": {
    "planningId": "expand.foundation.shared-collection-contracts.04",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-string-contracts.01.v3": {
    "planningId": "expand.foundation.shared-string-contracts.01",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-string-contracts.02.v3": {
    "planningId": "expand.foundation.shared-string-contracts.02",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-string-contracts.03.v3": {
    "planningId": "expand.foundation.shared-string-contracts.03",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-string-contracts.04.v3": {
    "planningId": "expand.foundation.shared-string-contracts.04",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-reliable-code.01.v3": {
    "planningId": "expand.foundation.shared-reliable-code.01",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-reliable-code.02.v3": {
    "planningId": "expand.foundation.shared-reliable-code.02",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.beginner.shared-reliable-code.03.v3": {
    "planningId": "expand.foundation.shared-reliable-code.03",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "shared_programming"
  },
  "kinetic.interview.001.v2": {
    "planningId": "plan.interview.001",
    "skillId": "interview.communication",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.002.v2": {
    "planningId": "plan.interview.002",
    "skillId": "resume.content_quality",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.003.v2": {
    "planningId": "plan.interview.003",
    "skillId": "technical_interview.code_walkthrough",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.005.v2": {
    "planningId": "plan.interview.005",
    "skillId": "behavioral_interview.ownership",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.006.v2": {
    "planningId": "plan.interview.006",
    "skillId": "technical_interview.communication_during_interview",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.008.v2": {
    "planningId": "plan.interview.008",
    "skillId": "technical_interview.communication_during_interview",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.009.v2": {
    "planningId": "plan.interview.009",
    "skillId": "technical_interview.complexity_explanation",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.010.v2": {
    "planningId": "plan.interview.010",
    "skillId": "technical_interview.edge_case_handling",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.011.v2": {
    "planningId": "plan.interview.011",
    "skillId": "technical_interview.debugging_interview",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.016.v2": {
    "planningId": "plan.interview.016",
    "skillId": "interview.communication",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.018.v2": {
    "planningId": "plan.interview.018",
    "skillId": "behavioral.communication",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.019.v2": {
    "planningId": "plan.interview.019",
    "skillId": "interview.communication",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.012.v2": {
    "planningId": "plan.interview.012",
    "skillId": "interview.technical",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.013.v2": {
    "planningId": "plan.interview.013",
    "skillId": "cs_fundamentals.oops",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.014.v2": {
    "planningId": "plan.interview.014",
    "skillId": "cs_fundamentals.operating_systems",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.015.v2": {
    "planningId": "plan.interview.015",
    "skillId": "cs_fundamentals.networking",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.017.v2": {
    "planningId": "plan.interview.017",
    "skillId": "interview.communication",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.020.v3": {
    "planningId": "expand.interview.020",
    "skillId": "behavioral_interview.star_method",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.021.v3": {
    "planningId": "expand.interview.021",
    "skillId": "behavioral_interview.star_method",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.022.v3": {
    "planningId": "expand.interview.022",
    "skillId": "behavioral_interview.star_method",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.023.v3": {
    "planningId": "expand.interview.023",
    "skillId": "behavioral_interview.star_method",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.024.v3": {
    "planningId": "expand.interview.024",
    "skillId": "behavioral_interview.teamwork_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.025.v3": {
    "planningId": "expand.interview.025",
    "skillId": "behavioral_interview.teamwork_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.026.v3": {
    "planningId": "expand.interview.026",
    "skillId": "behavioral_interview.teamwork_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.027.v3": {
    "planningId": "expand.interview.027",
    "skillId": "behavioral_interview.teamwork_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.028.v3": {
    "planningId": "expand.interview.028",
    "skillId": "behavioral_interview.conflict_resolution",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.029.v3": {
    "planningId": "expand.interview.029",
    "skillId": "behavioral_interview.conflict_resolution",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.030.v3": {
    "planningId": "expand.interview.030",
    "skillId": "behavioral_interview.conflict_resolution",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.031.v3": {
    "planningId": "expand.interview.031",
    "skillId": "behavioral_interview.conflict_resolution",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.032.v3": {
    "planningId": "expand.interview.032",
    "skillId": "behavioral_interview.failure_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.033.v3": {
    "planningId": "expand.interview.033",
    "skillId": "behavioral_interview.failure_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.034.v3": {
    "planningId": "expand.interview.034",
    "skillId": "behavioral_interview.failure_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.035.v3": {
    "planningId": "expand.interview.035",
    "skillId": "behavioral_interview.failure_stories",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.036.v3": {
    "planningId": "expand.interview.036",
    "skillId": "behavioral_interview.leadership_examples",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.037.v3": {
    "planningId": "expand.interview.037",
    "skillId": "behavioral_interview.leadership_examples",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.038.v3": {
    "planningId": "expand.interview.038",
    "skillId": "behavioral_interview.leadership_examples",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.039.v3": {
    "planningId": "expand.interview.039",
    "skillId": "behavioral_interview.leadership_examples",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.040.v3": {
    "planningId": "expand.interview.040",
    "skillId": "behavioral_interview.time_management",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.041.v3": {
    "planningId": "expand.interview.041",
    "skillId": "behavioral_interview.time_management",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.042.v3": {
    "planningId": "expand.interview.042",
    "skillId": "behavioral_interview.time_management",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.043.v3": {
    "planningId": "expand.interview.043",
    "skillId": "behavioral_interview.time_management",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.044.v3": {
    "planningId": "expand.interview.044",
    "skillId": "behavioral_interview.adaptability",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.045.v3": {
    "planningId": "expand.interview.045",
    "skillId": "behavioral_interview.adaptability",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.046.v3": {
    "planningId": "expand.interview.046",
    "skillId": "behavioral_interview.adaptability",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.047.v3": {
    "planningId": "expand.interview.047",
    "skillId": "behavioral_interview.adaptability",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.048.v3": {
    "planningId": "expand.interview.048",
    "skillId": "behavioral_interview.customer_focus",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.049.v3": {
    "planningId": "expand.interview.049",
    "skillId": "behavioral_interview.customer_focus",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.050.v3": {
    "planningId": "expand.interview.050",
    "skillId": "behavioral_interview.customer_focus",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.051.v3": {
    "planningId": "expand.interview.051",
    "skillId": "behavioral_interview.customer_focus",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.052.v3": {
    "planningId": "expand.interview.052",
    "skillId": "behavioral_interview.ownership",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.053.v3": {
    "planningId": "expand.interview.053",
    "skillId": "behavioral_interview.ownership",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.054.v3": {
    "planningId": "expand.interview.054",
    "skillId": "behavioral_interview.ownership",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.055.v3": {
    "planningId": "expand.interview.055",
    "skillId": "behavioral_interview.ownership",
    "version": "1.0.0",
    "mode": "interview",
    "domain": "interview"
  },
  "kinetic.interview.extension.056.v3": {
    "planningId": "expand.interview.056",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.057.v3": {
    "planningId": "expand.interview.057",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.058.v3": {
    "planningId": "expand.interview.058",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.059.v3": {
    "planningId": "expand.interview.059",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.060.v3": {
    "planningId": "expand.interview.060",
    "skillId": "technical_interview.edge_case_handling",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.061.v3": {
    "planningId": "expand.interview.061",
    "skillId": "technical_interview.edge_case_handling",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.062.v3": {
    "planningId": "expand.interview.062",
    "skillId": "technical_interview.edge_case_handling",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.063.v3": {
    "planningId": "expand.interview.063",
    "skillId": "technical_interview.edge_case_handling",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.064.v3": {
    "planningId": "expand.interview.064",
    "skillId": "technical_interview.complexity_explanation",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.065.v3": {
    "planningId": "expand.interview.065",
    "skillId": "technical_interview.complexity_explanation",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.066.v3": {
    "planningId": "expand.interview.066",
    "skillId": "technical_interview.complexity_explanation",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.067.v3": {
    "planningId": "expand.interview.067",
    "skillId": "technical_interview.complexity_explanation",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.068.v3": {
    "planningId": "expand.interview.068",
    "skillId": "technical_interview.debugging_interview",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.069.v3": {
    "planningId": "expand.interview.069",
    "skillId": "technical_interview.debugging_interview",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.interview.extension.070.v3": {
    "planningId": "expand.interview.070",
    "skillId": "technical_interview.debugging_interview",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.dsa.pattern.hashing.14.v5": {
    "planningId": "expand.pattern.hashing.14",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.15.v5": {
    "planningId": "expand.pattern.hashing.15",
    "skillId": "dsa.frequency_counting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.16.v5": {
    "planningId": "expand.pattern.hashing.16",
    "skillId": "dsa.frequency_counting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.17.v5": {
    "planningId": "expand.pattern.hashing.17",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.two-pointers.14.v5": {
    "planningId": "expand.pattern.two-pointers.14",
    "skillId": "dsa.two_pointers",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.two-pointers.15.v5": {
    "planningId": "expand.pattern.two-pointers.15",
    "skillId": "dsa.two_pointers",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.two-pointers.17.v5": {
    "planningId": "expand.pattern.two-pointers.17",
    "skillId": "dsa.two_pointers",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.22.v5": {
    "planningId": "expand.pattern.dp.22",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.24.v5": {
    "planningId": "expand.pattern.dp.24",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.19.v5": {
    "planningId": "expand.pattern.scan.19",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.20.v5": {
    "planningId": "expand.pattern.scan.20",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.21.v5": {
    "planningId": "expand.pattern.scan.21",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.22.v5": {
    "planningId": "expand.pattern.scan.22",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.23.v5": {
    "planningId": "expand.pattern.scan.23",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sliding-window.13.v5": {
    "planningId": "expand.pattern.sliding-window.13",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sliding-window.15.v5": {
    "planningId": "expand.pattern.sliding-window.15",
    "skillId": "dsa.fixed_sliding_window",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sliding-window.16.v5": {
    "planningId": "expand.pattern.sliding-window.16",
    "skillId": "dsa.variable_sliding_window",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sliding-window.17.v5": {
    "planningId": "expand.pattern.sliding-window.17",
    "skillId": "dsa.variable_sliding_window",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.17.v5": {
    "planningId": "expand.pattern.prefix.17",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.18.v5": {
    "planningId": "expand.pattern.prefix.18",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.19.v5": {
    "planningId": "expand.pattern.prefix.19",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.20.v5": {
    "planningId": "expand.pattern.prefix.20",
    "skillId": "dsa.prefix_sum",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.17.v5": {
    "planningId": "expand.pattern.binary-search.17",
    "skillId": "dsa.boundary_search",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.19.v5": {
    "planningId": "expand.pattern.binary-search.19",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.20.v5": {
    "planningId": "expand.pattern.binary-search.20",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.21.v5": {
    "planningId": "expand.pattern.binary-search.21",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.15.v5": {
    "planningId": "expand.pattern.sorting.15",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.16.v5": {
    "planningId": "expand.pattern.sorting.16",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.17.v5": {
    "planningId": "expand.pattern.sorting.17",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.18.v5": {
    "planningId": "expand.pattern.sorting.18",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.19.v5": {
    "planningId": "expand.pattern.sorting.19",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.20.v5": {
    "planningId": "expand.pattern.sorting.20",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.13.v5": {
    "planningId": "expand.pattern.graph.13",
    "skillId": "dsa.dfs",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.14.v5": {
    "planningId": "expand.pattern.graph.14",
    "skillId": "dsa.dfs",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.15.v5": {
    "planningId": "expand.pattern.graph.15",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.16.v5": {
    "planningId": "expand.pattern.graph.16",
    "skillId": "dsa.bfs",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.17.v5": {
    "planningId": "expand.pattern.graph.17",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph.18.v5": {
    "planningId": "expand.pattern.graph.18",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "mode": "algorithm",
    "domain": "dsa"
  },
  "kinetic.c.005.v1": {
    "planningId": "plan.c.005",
    "skillId": "c.type_casting_c",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "c"
  },
  "kinetic.c.048.v1": {
    "planningId": "plan.c.048",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "c"
  },
  "kinetic.cpp.047.v1": {
    "planningId": "plan.cpp.047",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "cpp"
  },
  "kinetic.cpp.015.v1": {
    "planningId": "plan.cpp.015",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "cpp"
  },
  "kinetic.python.021.v1": {
    "planningId": "plan.python.021",
    "skillId": "python.mutable_immutable",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "python"
  },
  "kinetic.python.027.v1": {
    "planningId": "plan.python.027",
    "skillId": "python.generators",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "python"
  },
  "kinetic.java.011.v1": {
    "planningId": "plan.java.011",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "java"
  },
  "kinetic.java.023.v1": {
    "planningId": "plan.java.023",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "java"
  },
  "kinetic.pseudocode.010.v1": {
    "planningId": "plan.pseudocode.010",
    "skillId": "pseudocode.off_by_one_detection",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "pseudocode"
  },
  "kinetic.ct.029.v1": {
    "planningId": "plan.ct.029",
    "skillId": "computational_thinking.algorithmic_thinking",
    "version": "1.0.0",
    "mode": "scenario",
    "domain": "ct"
  },
  "kinetic.dbms.004.v1": {
    "planningId": "plan.dbms.004",
    "skillId": "sql.normalization",
    "version": "1.0.0",
    "mode": "scenario",
    "domain": "dbms"
  },
  "kinetic.dbms.014.v1": {
    "planningId": "plan.dbms.014",
    "skillId": "sql.acid_transactions",
    "version": "1.0.0",
    "mode": "scenario",
    "domain": "dbms"
  },
  "kinetic.cn.016.v1": {
    "planningId": "plan.cn.016",
    "skillId": "networking.tcp_ip_stack",
    "version": "1.0.0",
    "mode": "scenario",
    "domain": "cn"
  },
  "kinetic.reasoning.013.v1": {
    "planningId": "plan.reasoning.013",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "mode": "scenario",
    "domain": "reasoning"
  },
  "kinetic.interview.007.v1": {
    "planningId": "plan.interview.007",
    "skillId": "technical_interview.problem_solving_approach",
    "version": "1.0.0",
    "mode": "technical",
    "domain": "interview"
  },
  "kinetic.c.001.v1": {
    "planningId": "plan.c.001",
    "skillId": "c.preprocessor",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "c"
  },
  "kinetic.c.025.v1": {
    "planningId": "plan.c.025",
    "skillId": "c.strings_c",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "c"
  },
  "kinetic.cpp.001.v1": {
    "planningId": "plan.cpp.001",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "cpp"
  },
  "kinetic.cpp.017.v1": {
    "planningId": "plan.cpp.017",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "mode": "experiment",
    "domain": "cpp"
  }
};
export function transferBindingFor(slug:string):TransferBinding|undefined{return Object.prototype.hasOwnProperty.call(transferBindings,slug)?transferBindings[slug]:Object.prototype.hasOwnProperty.call(expansion01TransferBindings,slug)?expansion01TransferBindings[slug]:undefined}
