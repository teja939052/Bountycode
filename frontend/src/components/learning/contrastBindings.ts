import {batch12BContrast} from "./batch12BBindings";
import {batch12AContrast} from "./batch12ABindings";
import {batch11ProgrammingContrast} from "./batch11ProgrammingBindings";
// Exact authored identities; no inference from titles, and no draft answer data.
// Source: locked kinetic curriculum, reviewed for structural eligibility only.
export type ContrastBinding={planningId:string;skillId:string;version:string;domain:string};
export const contrastBindings:Readonly<Record<string,ContrastBinding>>={
  ...batch11ProgrammingContrast,
  ...batch12AContrast,
  ...batch12BContrast,
  "kinetic.java.002.v2": {
    "planningId": "plan.java.002",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.003.v2": {
    "planningId": "plan.java.003",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.004.v2": {
    "planningId": "plan.java.004",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.005.v2": {
    "planningId": "plan.java.005",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.006.v2": {
    "planningId": "plan.java.006",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.007.v2": {
    "planningId": "plan.java.007",
    "skillId": "coding.arrays",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.008.v2": {
    "planningId": "plan.java.008",
    "skillId": "coding.conditions",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.009.v2": {
    "planningId": "plan.java.009",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.010.v2": {
    "planningId": "plan.java.010",
    "skillId": "java.method_overloading",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.012.v2": {
    "planningId": "plan.java.012",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.013.v2": {
    "planningId": "plan.java.013",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.014.v2": {
    "planningId": "plan.java.014",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.015.v2": {
    "planningId": "plan.java.015",
    "skillId": "java.static_keyword",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.016.v2": {
    "planningId": "plan.java.016",
    "skillId": "java.access_modifiers",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.017.v2": {
    "planningId": "plan.java.017",
    "skillId": "java.inheritance_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.019.v2": {
    "planningId": "plan.java.019",
    "skillId": "java.method_overriding",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.020.v2": {
    "planningId": "plan.java.020",
    "skillId": "java.abstract_classes",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.021.v2": {
    "planningId": "plan.java.021",
    "skillId": "java.interfaces",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.022.v2": {
    "planningId": "plan.java.022",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.024.v2": {
    "planningId": "plan.java.024",
    "skillId": "java.exception_handling_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.025.v2": {
    "planningId": "plan.java.025",
    "skillId": "java.exception_handling_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.026.v2": {
    "planningId": "plan.java.026",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.027.v2": {
    "planningId": "plan.java.027",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.028.v2": {
    "planningId": "plan.java.028",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.029.v2": {
    "planningId": "plan.java.029",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.030.v2": {
    "planningId": "plan.java.030",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.031.v2": {
    "planningId": "plan.java.031",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.032.v2": {
    "planningId": "plan.java.032",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.033.v2": {
    "planningId": "plan.java.033",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.034.v2": {
    "planningId": "plan.java.034",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.035.v2": {
    "planningId": "plan.java.035",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.036.v2": {
    "planningId": "plan.java.036",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.037.v2": {
    "planningId": "plan.java.037",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.038.v2": {
    "planningId": "plan.java.038",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.039.v2": {
    "planningId": "plan.java.039",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.040.v2": {
    "planningId": "plan.java.040",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.041.v2": {
    "planningId": "plan.java.041",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.042.v2": {
    "planningId": "plan.java.042",
    "skillId": "coding.files",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.043.v2": {
    "planningId": "plan.java.043",
    "skillId": "java.exception_handling_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.044.v2": {
    "planningId": "plan.java.044",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.045.v2": {
    "planningId": "plan.java.045",
    "skillId": "java.multithreading",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.046.v2": {
    "planningId": "plan.java.046",
    "skillId": "java.multithreading",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.047.v2": {
    "planningId": "plan.java.047",
    "skillId": "java.multithreading",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.048.v2": {
    "planningId": "plan.java.048",
    "skillId": "java.garbage_collection_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.049.v2": {
    "planningId": "plan.java.049",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.01.v2": {
    "planningId": "expand.java.application.01",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.02.v2": {
    "planningId": "expand.java.application.02",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.03.v2": {
    "planningId": "expand.java.application.03",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.04.v2": {
    "planningId": "expand.java.application.04",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.05.v2": {
    "planningId": "expand.java.application.05",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.06.v2": {
    "planningId": "expand.java.application.06",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.07.v2": {
    "planningId": "expand.java.application.07",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.08.v2": {
    "planningId": "expand.java.application.08",
    "skillId": "coding.arrays",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.09.v2": {
    "planningId": "expand.java.application.09",
    "skillId": "coding.arrays",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.10.v2": {
    "planningId": "expand.java.application.10",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.11.v2": {
    "planningId": "expand.java.application.11",
    "skillId": "coding.conditions",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.12.v2": {
    "planningId": "expand.java.application.12",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.13.v2": {
    "planningId": "expand.java.application.13",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.14.v2": {
    "planningId": "expand.java.application.14",
    "skillId": "java.final_keyword",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.15.v2": {
    "planningId": "expand.java.application.15",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.16.v2": {
    "planningId": "expand.java.application.16",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.17.v2": {
    "planningId": "expand.java.application.17",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.18.v2": {
    "planningId": "expand.java.application.18",
    "skillId": "coding.recursion",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.19.v2": {
    "planningId": "expand.java.application.19",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.20.v2": {
    "planningId": "expand.java.application.20",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.21.v2": {
    "planningId": "expand.java.application.21",
    "skillId": "java.inheritance_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.22.v2": {
    "planningId": "expand.java.application.22",
    "skillId": "java.inheritance_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.23.v2": {
    "planningId": "expand.java.application.23",
    "skillId": "java.static_keyword",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.24.v2": {
    "planningId": "expand.java.application.24",
    "skillId": "java.interfaces",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.25.v2": {
    "planningId": "expand.java.application.25",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.26.v2": {
    "planningId": "expand.java.application.26",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.27.v2": {
    "planningId": "expand.java.application.27",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.28.v2": {
    "planningId": "expand.java.application.28",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.29.v2": {
    "planningId": "expand.java.application.29",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.30.v2": {
    "planningId": "expand.java.application.30",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.31.v2": {
    "planningId": "expand.java.application.31",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.32.v2": {
    "planningId": "expand.java.application.32",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.33.v2": {
    "planningId": "expand.java.application.33",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.34.v2": {
    "planningId": "expand.java.application.34",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.35.v2": {
    "planningId": "expand.java.application.35",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.36.v2": {
    "planningId": "expand.java.application.36",
    "skillId": "java.streams_lambda",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.application.37.v2": {
    "planningId": "expand.java.application.37",
    "skillId": "java.multithreading",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.01.v2": {
    "planningId": "expand.java.transfer.01",
    "skillId": "java.bytecode",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.02.v2": {
    "planningId": "expand.java.transfer.02",
    "skillId": "java.jvm_architecture",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.03.v2": {
    "planningId": "expand.java.transfer.03",
    "skillId": "java.jvm_architecture",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.04.v2": {
    "planningId": "expand.java.transfer.04",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.05.v2": {
    "planningId": "expand.java.transfer.05",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.06.v2": {
    "planningId": "expand.java.transfer.06",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.07.v2": {
    "planningId": "expand.java.transfer.07",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.08.v2": {
    "planningId": "expand.java.transfer.08",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.09.v2": {
    "planningId": "expand.java.transfer.09",
    "skillId": "coding.arrays",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.10.v2": {
    "planningId": "expand.java.transfer.10",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.11.v2": {
    "planningId": "expand.java.transfer.11",
    "skillId": "dsa.boundary_search",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.12.v2": {
    "planningId": "expand.java.transfer.12",
    "skillId": "dsa.heap_selection",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.13.v2": {
    "planningId": "expand.java.transfer.13",
    "skillId": "dsa.frequency_counting",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.14.v2": {
    "planningId": "expand.java.transfer.14",
    "skillId": "dsa.sliding_window",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.15.v2": {
    "planningId": "expand.java.transfer.15",
    "skillId": "dsa.bfs",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.16.v2": {
    "planningId": "expand.java.transfer.16",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.17.v2": {
    "planningId": "expand.java.transfer.17",
    "skillId": "java.collections_framework",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.java.transfer.18.v2": {
    "planningId": "expand.java.transfer.18",
    "skillId": "java.classes_objects_java",
    "version": "1.0.0",
    "domain": "java"
  },
  "kinetic.python.002.v2": {
    "planningId": "plan.python.002",
    "skillId": "coding.types",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.003.v2": {
    "planningId": "plan.python.003",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.004.v2": {
    "planningId": "plan.python.004",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.005.v2": {
    "planningId": "plan.python.005",
    "skillId": "coding.lists",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.006.v2": {
    "planningId": "plan.python.006",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.007.v2": {
    "planningId": "plan.python.007",
    "skillId": "coding.sets",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.008.v2": {
    "planningId": "plan.python.008",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.009.v2": {
    "planningId": "plan.python.009",
    "skillId": "python.mutable_immutable",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.010.v2": {
    "planningId": "plan.python.010",
    "skillId": "python.object_references",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.011.v2": {
    "planningId": "plan.python.011",
    "skillId": "python.object_references",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.012.v2": {
    "planningId": "plan.python.012",
    "skillId": "python.object_references",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.013.v2": {
    "planningId": "plan.python.013",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.014.v2": {
    "planningId": "plan.python.014",
    "skillId": "coding.expressions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.015.v2": {
    "planningId": "plan.python.015",
    "skillId": "coding.conditions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.016.v2": {
    "planningId": "plan.python.016",
    "skillId": "coding.loops",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.017.v2": {
    "planningId": "plan.python.017",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.019.v2": {
    "planningId": "plan.python.019",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.020.v2": {
    "planningId": "plan.python.020",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.022.v2": {
    "planningId": "plan.python.022",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.023.v2": {
    "planningId": "plan.python.023",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.024.v2": {
    "planningId": "plan.python.024",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.025.v2": {
    "planningId": "plan.python.025",
    "skillId": "python.decorators",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.026.v2": {
    "planningId": "plan.python.026",
    "skillId": "python.generators",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.028.v2": {
    "planningId": "plan.python.028",
    "skillId": "coding.exceptions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.029.v2": {
    "planningId": "plan.python.029",
    "skillId": "python.context_managers",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.030.v2": {
    "planningId": "plan.python.030",
    "skillId": "coding.files",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.031.v2": {
    "planningId": "plan.python.031",
    "skillId": "coding.modules",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.032.v2": {
    "planningId": "plan.python.032",
    "skillId": "python.pip_modules",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.033.v2": {
    "planningId": "plan.python.033",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.034.v2": {
    "planningId": "plan.python.034",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.035.v2": {
    "planningId": "plan.python.035",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.036.v2": {
    "planningId": "plan.python.036",
    "skillId": "coding.inheritance",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.037.v2": {
    "planningId": "plan.python.037",
    "skillId": "python.multiple_inheritance",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.038.v2": {
    "planningId": "plan.python.038",
    "skillId": "coding.encapsulation",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.039.v2": {
    "planningId": "plan.python.039",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.040.v2": {
    "planningId": "plan.python.040",
    "skillId": "coding.type_checking",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.041.v2": {
    "planningId": "plan.python.041",
    "skillId": "python.object_references",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.042.v2": {
    "planningId": "plan.python.042",
    "skillId": "python.mutable_immutable",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.043.v2": {
    "planningId": "plan.python.043",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.044.v2": {
    "planningId": "plan.python.044",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.045.v2": {
    "planningId": "plan.python.045",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.046.v2": {
    "planningId": "plan.python.046",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.047.v2": {
    "planningId": "plan.python.047",
    "skillId": "coding.recursion",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.048.v2": {
    "planningId": "plan.python.048",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.049.v2": {
    "planningId": "plan.python.049",
    "skillId": "python.virtual_environments",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.050.v2": {
    "planningId": "plan.python.050",
    "skillId": "coding.functions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.unpacking.v2": {
    "planningId": "expand.python.unpacking",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.swap.v2": {
    "planningId": "expand.python.swap",
    "skillId": "python.object_references",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.negative-index.v2": {
    "planningId": "expand.python.negative-index",
    "skillId": "coding.lists",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.slice-copy.v2": {
    "planningId": "expand.python.slice-copy",
    "skillId": "python.mutable_immutable",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.list-remove.v2": {
    "planningId": "expand.python.list-remove",
    "skillId": "coding.lists",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.list-insert.v2": {
    "planningId": "expand.python.list-insert",
    "skillId": "coding.lists",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dict-membership.v2": {
    "planningId": "expand.python.dict-membership",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dict-setdefault.v2": {
    "planningId": "expand.python.dict-setdefault",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dict-items.v2": {
    "planningId": "expand.python.dict-items",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dict-update.v2": {
    "planningId": "expand.python.dict-update",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.set-algebra.v2": {
    "planningId": "expand.python.set-algebra",
    "skillId": "coding.sets",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.set-discard.v2": {
    "planningId": "expand.python.set-discard",
    "skillId": "coding.sets",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.string-split.v2": {
    "planningId": "expand.python.string-split",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.string-join.v2": {
    "planningId": "expand.python.string-join",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.string-find.v2": {
    "planningId": "expand.python.string-find",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.string-strip.v2": {
    "planningId": "expand.python.string-strip",
    "skillId": "coding.strings",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.format-string.v2": {
    "planningId": "expand.python.format-string",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.input-parsing.v2": {
    "planningId": "expand.python.input-parsing",
    "skillId": "coding.input_output",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.enumerate.v2": {
    "planningId": "expand.python.enumerate",
    "skillId": "coding.for_loops",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.zip.v2": {
    "planningId": "expand.python.zip",
    "skillId": "coding.collections",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.loop-else.v2": {
    "planningId": "expand.python.loop-else",
    "skillId": "coding.loop_control",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.any-all.v2": {
    "planningId": "expand.python.any-all",
    "skillId": "coding.booleans",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dict-comprehension.v2": {
    "planningId": "expand.python.dict-comprehension",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.generator-expression.v2": {
    "planningId": "expand.python.generator-expression",
    "skillId": "python.generators",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.iterator-default.v2": {
    "planningId": "expand.python.iterator-default",
    "skillId": "python.generators",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.args.v2": {
    "planningId": "expand.python.args",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.kwargs.v2": {
    "planningId": "expand.python.kwargs",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.keyword-only.v2": {
    "planningId": "expand.python.keyword-only",
    "skillId": "coding.parameters",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.nonlocal.v2": {
    "planningId": "expand.python.nonlocal",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.late-binding.v2": {
    "planningId": "expand.python.late-binding",
    "skillId": "coding.scope",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.exception-else-finally.v2": {
    "planningId": "expand.python.exception-else-finally",
    "skillId": "coding.exceptions",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.raise-validation.v2": {
    "planningId": "expand.python.raise-validation",
    "skillId": "coding.error_handling",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.custom-context.v2": {
    "planningId": "expand.python.custom-context",
    "skillId": "python.context_managers",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.json-roundtrip.v2": {
    "planningId": "expand.python.json-roundtrip",
    "skillId": "coding.json",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dunder-length.v2": {
    "planningId": "expand.python.dunder-length",
    "skillId": "python.dunder_methods",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.dunder-repr.v2": {
    "planningId": "expand.python.dunder-repr",
    "skillId": "python.dunder_methods",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.class-method.v2": {
    "planningId": "expand.python.class-method",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.static-method.v2": {
    "planningId": "expand.python.static-method",
    "skillId": "coding.classes",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.deque-bfs.v2": {
    "planningId": "expand.python.deque-bfs",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.defaultdict.v2": {
    "planningId": "expand.python.defaultdict",
    "skillId": "coding.dicts",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.transfer.01.v2": {
    "planningId": "expand.python.transfer.01",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.transfer.02.v2": {
    "planningId": "expand.python.transfer.02",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.transfer.03.v2": {
    "planningId": "expand.python.transfer.03",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.python.transfer.04.v2": {
    "planningId": "expand.python.transfer.04",
    "skillId": "coding.data_structures",
    "version": "1.0.0",
    "domain": "python"
  },
  "kinetic.cpp.006.v2": {
    "planningId": "plan.cpp.006",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.007.v2": {
    "planningId": "plan.cpp.007",
    "skillId": "cpp.encapsulation",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.008.v2": {
    "planningId": "plan.cpp.008",
    "skillId": "cpp.constructors_destructors",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.009.v2": {
    "planningId": "plan.cpp.009",
    "skillId": "cpp.constructors_destructors",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.010.v2": {
    "planningId": "plan.cpp.010",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.011.v2": {
    "planningId": "plan.cpp.011",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.012.v2": {
    "planningId": "plan.cpp.012",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.013.v2": {
    "planningId": "plan.cpp.013",
    "skillId": "cpp.move_semantics",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.014.v2": {
    "planningId": "plan.cpp.014",
    "skillId": "cpp.move_semantics",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.016.v2": {
    "planningId": "plan.cpp.016",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.018.v2": {
    "planningId": "plan.cpp.018",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.019.v2": {
    "planningId": "plan.cpp.019",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.020.v2": {
    "planningId": "plan.cpp.020",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.021.v2": {
    "planningId": "plan.cpp.021",
    "skillId": "cpp.inheritance",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.022.v2": {
    "planningId": "plan.cpp.022",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.023.v2": {
    "planningId": "plan.cpp.023",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.024.v2": {
    "planningId": "plan.cpp.024",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.025.v2": {
    "planningId": "plan.cpp.025",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.026.v2": {
    "planningId": "plan.cpp.026",
    "skillId": "cpp.inheritance",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.027.v2": {
    "planningId": "plan.cpp.027",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.028.v2": {
    "planningId": "plan.cpp.028",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.029.v2": {
    "planningId": "plan.cpp.029",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.030.v2": {
    "planningId": "plan.cpp.030",
    "skillId": "cpp.exception_handling_cpp",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.031.v2": {
    "planningId": "plan.cpp.031",
    "skillId": "cpp.exception_handling_cpp",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.032.v2": {
    "planningId": "plan.cpp.032",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.033.v2": {
    "planningId": "plan.cpp.033",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.034.v2": {
    "planningId": "plan.cpp.034",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.035.v2": {
    "planningId": "plan.cpp.035",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.036.v2": {
    "planningId": "plan.cpp.036",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.037.v2": {
    "planningId": "plan.cpp.037",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.038.v2": {
    "planningId": "plan.cpp.038",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.039.v2": {
    "planningId": "plan.cpp.039",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.040.v2": {
    "planningId": "plan.cpp.040",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.041.v2": {
    "planningId": "plan.cpp.041",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.042.v2": {
    "planningId": "plan.cpp.042",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.043.v2": {
    "planningId": "plan.cpp.043",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.044.v2": {
    "planningId": "plan.cpp.044",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.045.v2": {
    "planningId": "plan.cpp.045",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.046.v2": {
    "planningId": "plan.cpp.046",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.048.v2": {
    "planningId": "plan.cpp.048",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.049.v2": {
    "planningId": "plan.cpp.049",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.050.v2": {
    "planningId": "plan.cpp.050",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.051.v2": {
    "planningId": "plan.cpp.051",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.052.v2": {
    "planningId": "plan.cpp.052",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.053.v2": {
    "planningId": "plan.cpp.053",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.054.v2": {
    "planningId": "plan.cpp.054",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.055.v2": {
    "planningId": "plan.cpp.055",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.056.v2": {
    "planningId": "plan.cpp.056",
    "skillId": "cpp.move_semantics",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.057.v2": {
    "planningId": "plan.cpp.057",
    "skillId": "cpp.move_semantics",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.058.v2": {
    "planningId": "plan.cpp.058",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.059.v2": {
    "planningId": "plan.cpp.059",
    "skillId": "coding.testing",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.reference-mutation.v2": {
    "planningId": "expand.cpp.reference-mutation",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.const-reference.v2": {
    "planningId": "expand.cpp.const-reference",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.auto-deduction.v2": {
    "planningId": "expand.cpp.auto-deduction",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.range-for.v2": {
    "planningId": "expand.cpp.range-for",
    "skillId": "cpp.stl_containers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.brace-init.v2": {
    "planningId": "expand.cpp.brace-init",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.explicit-conversion.v2": {
    "planningId": "expand.cpp.explicit-conversion",
    "skillId": "cpp.constructors_destructors",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.delegating-constructor.v2": {
    "planningId": "expand.cpp.delegating-constructor",
    "skillId": "cpp.constructors_destructors",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.static-member.v2": {
    "planningId": "expand.cpp.static-member",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.const-member-overload.v2": {
    "planningId": "expand.cpp.const-member-overload",
    "skillId": "cpp.encapsulation",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.operator-plus.v2": {
    "planningId": "expand.cpp.operator-plus",
    "skillId": "cpp.operator_overloading",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.equality-contract.v2": {
    "planningId": "expand.cpp.equality-contract",
    "skillId": "cpp.operator_overloading",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.deleted-copy.v2": {
    "planningId": "expand.cpp.deleted-copy",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.self-assignment.v2": {
    "planningId": "expand.cpp.self-assignment",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.move-valid-state.v2": {
    "planningId": "expand.cpp.move-valid-state",
    "skillId": "cpp.move_semantics",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.unique-reset.v2": {
    "planningId": "expand.cpp.unique-reset",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.unique-borrow.v2": {
    "planningId": "expand.cpp.unique-borrow",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.weak-observation.v2": {
    "planningId": "expand.cpp.weak-observation",
    "skillId": "cpp.smart_pointers",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.base-construction.v2": {
    "planningId": "expand.cpp.base-construction",
    "skillId": "cpp.object_lifetime",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.override-signature.v2": {
    "planningId": "expand.cpp.override-signature",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.nonvirtual-dispatch.v2": {
    "planningId": "expand.cpp.nonvirtual-dispatch",
    "skillId": "cpp.polymorphism",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.composition.v2": {
    "planningId": "expand.cpp.composition",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.template-class.v2": {
    "planningId": "expand.cpp.template-class",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.non-type-template.v2": {
    "planningId": "expand.cpp.non-type-template",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.template-specialization.v2": {
    "planningId": "expand.cpp.template-specialization",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.constexpr.v2": {
    "planningId": "expand.cpp.constexpr",
    "skillId": "cpp.templates",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.structured-bindings.v2": {
    "planningId": "expand.cpp.structured-bindings",
    "skillId": "cpp.classes_objects",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.pair-lexicographic.v2": {
    "planningId": "expand.cpp.pair-lexicographic",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.cpp.lambda-mutable.v2": {
    "planningId": "expand.cpp.lambda-mutable",
    "skillId": "cpp.stl_algorithms",
    "version": "1.0.0",
    "domain": "cpp"
  },
  "kinetic.dsa.pattern.binary-search.01.v3": {
    "planningId": "expand.pattern.binary-search.01",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.02.v3": {
    "planningId": "expand.pattern.binary-search.02",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.03.v3": {
    "planningId": "expand.pattern.binary-search.03",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.04.v3": {
    "planningId": "expand.pattern.binary-search.04",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.05.v3": {
    "planningId": "expand.pattern.binary-search.05",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.06.v3": {
    "planningId": "expand.pattern.binary-search.06",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.07.v3": {
    "planningId": "expand.pattern.binary-search.07",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.08.v3": {
    "planningId": "expand.pattern.binary-search.08",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.09.v3": {
    "planningId": "expand.pattern.binary-search.09",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.10.v3": {
    "planningId": "expand.pattern.binary-search.10",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.11.v3": {
    "planningId": "expand.pattern.binary-search.11",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.12.v3": {
    "planningId": "expand.pattern.binary-search.12",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.13.v3": {
    "planningId": "expand.pattern.binary-search.13",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.01.v3": {
    "planningId": "expand.pattern.hashing.01",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.02.v3": {
    "planningId": "expand.pattern.hashing.02",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.03.v3": {
    "planningId": "expand.pattern.hashing.03",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.04.v3": {
    "planningId": "expand.pattern.hashing.04",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.05.v3": {
    "planningId": "expand.pattern.hashing.05",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.06.v3": {
    "planningId": "expand.pattern.hashing.06",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.07.v3": {
    "planningId": "expand.pattern.hashing.07",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.08.v3": {
    "planningId": "expand.pattern.hashing.08",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.09.v3": {
    "planningId": "expand.pattern.hashing.09",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.10.v3": {
    "planningId": "expand.pattern.hashing.10",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.11.v3": {
    "planningId": "expand.pattern.hashing.11",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.hashing.12.v3": {
    "planningId": "expand.pattern.hashing.12",
    "skillId": "dsa.hashing",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.01.v3": {
    "planningId": "expand.pattern.heap.01",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.02.v3": {
    "planningId": "expand.pattern.heap.02",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.03.v3": {
    "planningId": "expand.pattern.heap.03",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.04.v3": {
    "planningId": "expand.pattern.heap.04",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.05.v3": {
    "planningId": "expand.pattern.heap.05",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.06.v3": {
    "planningId": "expand.pattern.heap.06",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.01.v3": {
    "planningId": "expand.pattern.backtracking.01",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.02.v3": {
    "planningId": "expand.pattern.backtracking.02",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.03.v3": {
    "planningId": "expand.pattern.backtracking.03",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.04.v3": {
    "planningId": "expand.pattern.backtracking.04",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.05.v3": {
    "planningId": "expand.pattern.backtracking.05",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.06.v3": {
    "planningId": "expand.pattern.backtracking.06",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.07.v3": {
    "planningId": "expand.pattern.backtracking.07",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.08.v3": {
    "planningId": "expand.pattern.backtracking.08",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.09.v3": {
    "planningId": "expand.pattern.backtracking.09",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.10.v3": {
    "planningId": "expand.pattern.backtracking.10",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.11.v3": {
    "planningId": "expand.pattern.backtracking.11",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.backtracking.12.v3": {
    "planningId": "expand.pattern.backtracking.12",
    "skillId": "dsa.backtracking",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.01.v3": {
    "planningId": "expand.pattern.bst.01",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.02.v3": {
    "planningId": "expand.pattern.bst.02",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.03.v3": {
    "planningId": "expand.pattern.bst.03",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.04.v3": {
    "planningId": "expand.pattern.bst.04",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.05.v3": {
    "planningId": "expand.pattern.bst.05",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.06.v3": {
    "planningId": "expand.pattern.bst.06",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.07.v3": {
    "planningId": "expand.pattern.bst.07",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.08.v3": {
    "planningId": "expand.pattern.bst.08",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.09.v3": {
    "planningId": "expand.pattern.bst.09",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.bst.10.v3": {
    "planningId": "expand.pattern.bst.10",
    "skillId": "dsa.bst",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.01.v3": {
    "planningId": "expand.pattern.dp.01",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.02.v3": {
    "planningId": "expand.pattern.dp.02",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.03.v3": {
    "planningId": "expand.pattern.dp.03",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.04.v3": {
    "planningId": "expand.pattern.dp.04",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.05.v3": {
    "planningId": "expand.pattern.dp.05",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.06.v3": {
    "planningId": "expand.pattern.dp.06",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.07.v3": {
    "planningId": "expand.pattern.dp.07",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.08.v3": {
    "planningId": "expand.pattern.dp.08",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.09.v3": {
    "planningId": "expand.pattern.dp.09",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.10.v3": {
    "planningId": "expand.pattern.dp.10",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.11.v3": {
    "planningId": "expand.pattern.dp.11",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.12.v3": {
    "planningId": "expand.pattern.dp.12",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.13.v3": {
    "planningId": "expand.pattern.dp.13",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.14.v3": {
    "planningId": "expand.pattern.dp.14",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.15.v3": {
    "planningId": "expand.pattern.dp.15",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.16.v3": {
    "planningId": "expand.pattern.dp.16",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.17.v3": {
    "planningId": "expand.pattern.dp.17",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.18.v3": {
    "planningId": "expand.pattern.dp.18",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dp.19.v3": {
    "planningId": "expand.pattern.dp.19",
    "skillId": "dsa.dp",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.01.v3": {
    "planningId": "expand.pattern.dsu.01",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.02.v3": {
    "planningId": "expand.pattern.dsu.02",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.03.v3": {
    "planningId": "expand.pattern.dsu.03",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.04.v3": {
    "planningId": "expand.pattern.dsu.04",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.05.v3": {
    "planningId": "expand.pattern.dsu.05",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.06.v3": {
    "planningId": "expand.pattern.dsu.06",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.07.v3": {
    "planningId": "expand.pattern.dsu.07",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.08.v3": {
    "planningId": "expand.pattern.dsu.08",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.09.v3": {
    "planningId": "expand.pattern.dsu.09",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.10.v3": {
    "planningId": "expand.pattern.dsu.10",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.dsu.11.v3": {
    "planningId": "expand.pattern.dsu.11",
    "skillId": "dsa.union_find",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.01.v3": {
    "planningId": "expand.pattern.graph-order.01",
    "skillId": "dsa.topological_sort",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.02.v3": {
    "planningId": "expand.pattern.graph-order.02",
    "skillId": "dsa.topological_sort",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.03.v3": {
    "planningId": "expand.pattern.graph-order.03",
    "skillId": "dsa.topological_sort",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.04.v3": {
    "planningId": "expand.pattern.graph-order.04",
    "skillId": "dsa.topological_sort",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.05.v3": {
    "planningId": "expand.pattern.graph-order.05",
    "skillId": "dsa.bfs",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.06.v3": {
    "planningId": "expand.pattern.graph-order.06",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.07.v3": {
    "planningId": "expand.pattern.graph-order.07",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.08.v3": {
    "planningId": "expand.pattern.graph-order.08",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.09.v3": {
    "planningId": "expand.pattern.graph-order.09",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.10.v3": {
    "planningId": "expand.pattern.graph-order.10",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.graph-order.11.v3": {
    "planningId": "expand.pattern.graph-order.11",
    "skillId": "dsa.graph",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.01.v3": {
    "planningId": "expand.pattern.greedy.01",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.02.v3": {
    "planningId": "expand.pattern.greedy.02",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.03.v3": {
    "planningId": "expand.pattern.greedy.03",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.04.v3": {
    "planningId": "expand.pattern.greedy.04",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.05.v3": {
    "planningId": "expand.pattern.greedy.05",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.06.v3": {
    "planningId": "expand.pattern.greedy.06",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.07.v3": {
    "planningId": "expand.pattern.greedy.07",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.08.v3": {
    "planningId": "expand.pattern.greedy.08",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.09.v3": {
    "planningId": "expand.pattern.greedy.09",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.greedy.10.v3": {
    "planningId": "expand.pattern.greedy.10",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.09.v3": {
    "planningId": "expand.pattern.heap.09",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.10.v3": {
    "planningId": "expand.pattern.heap.10",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.11.v3": {
    "planningId": "expand.pattern.heap.11",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.heap.12.v3": {
    "planningId": "expand.pattern.heap.12",
    "skillId": "dsa.heap",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.01.v3": {
    "planningId": "expand.pattern.intervals.01",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.02.v3": {
    "planningId": "expand.pattern.intervals.02",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.03.v3": {
    "planningId": "expand.pattern.intervals.03",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.04.v3": {
    "planningId": "expand.pattern.intervals.04",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.05.v3": {
    "planningId": "expand.pattern.intervals.05",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.06.v3": {
    "planningId": "expand.pattern.intervals.06",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.07.v3": {
    "planningId": "expand.pattern.intervals.07",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.08.v3": {
    "planningId": "expand.pattern.intervals.08",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.09.v3": {
    "planningId": "expand.pattern.intervals.09",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.10.v3": {
    "planningId": "expand.pattern.intervals.10",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.intervals.11.v3": {
    "planningId": "expand.pattern.intervals.11",
    "skillId": "dsa.greedy",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.11.v3": {
    "planningId": "expand.pattern.scan.11",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.12.v3": {
    "planningId": "expand.pattern.scan.12",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.13.v3": {
    "planningId": "expand.pattern.scan.13",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.14.v3": {
    "planningId": "expand.pattern.scan.14",
    "skillId": "dsa.arrays",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.15.v3": {
    "planningId": "expand.pattern.scan.15",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.16.v3": {
    "planningId": "expand.pattern.scan.16",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.17.v3": {
    "planningId": "expand.pattern.scan.17",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.scan.18.v3": {
    "planningId": "expand.pattern.scan.18",
    "skillId": "dsa.bit_manipulation",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.13.v3": {
    "planningId": "expand.pattern.prefix.13",
    "skillId": "dsa.fenwick_tree",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.14.v3": {
    "planningId": "expand.pattern.prefix.14",
    "skillId": "dsa.fenwick_tree",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.15.v3": {
    "planningId": "expand.pattern.prefix.15",
    "skillId": "dsa.fenwick_tree",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.prefix.16.v3": {
    "planningId": "expand.pattern.prefix.16",
    "skillId": "dsa.segment_tree",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.14.v3": {
    "planningId": "expand.pattern.binary-search.14",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.binary-search.15.v3": {
    "planningId": "expand.pattern.binary-search.15",
    "skillId": "dsa.binary_search",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.13.v3": {
    "planningId": "expand.pattern.sorting.13",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.sorting.14.v3": {
    "planningId": "expand.pattern.sorting.14",
    "skillId": "dsa.sorting",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.01.v3": {
    "planningId": "expand.pattern.recursion.01",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.02.v3": {
    "planningId": "expand.pattern.recursion.02",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.03.v3": {
    "planningId": "expand.pattern.recursion.03",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.04.v3": {
    "planningId": "expand.pattern.recursion.04",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.05.v3": {
    "planningId": "expand.pattern.recursion.05",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.06.v3": {
    "planningId": "expand.pattern.recursion.06",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.07.v3": {
    "planningId": "expand.pattern.recursion.07",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.08.v3": {
    "planningId": "expand.pattern.recursion.08",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.09.v3": {
    "planningId": "expand.pattern.recursion.09",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.10.v3": {
    "planningId": "expand.pattern.recursion.10",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.recursion.11.v3": {
    "planningId": "expand.pattern.recursion.11",
    "skillId": "dsa.recursion",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.01.v3": {
    "planningId": "expand.pattern.tree.01",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.02.v3": {
    "planningId": "expand.pattern.tree.02",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.03.v3": {
    "planningId": "expand.pattern.tree.03",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.04.v3": {
    "planningId": "expand.pattern.tree.04",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.05.v3": {
    "planningId": "expand.pattern.tree.05",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.06.v3": {
    "planningId": "expand.pattern.tree.06",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.07.v3": {
    "planningId": "expand.pattern.tree.07",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.08.v3": {
    "planningId": "expand.pattern.tree.08",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  },
  "kinetic.dsa.pattern.tree.09.v3": {
    "planningId": "expand.pattern.tree.09",
    "skillId": "dsa.trees",
    "version": "1.0.0",
    "domain": "dsa"
  }
};
export function contrastBindingFor(slug:string):ContrastBinding|undefined{
 return Object.prototype.hasOwnProperty.call(contrastBindings,slug)?contrastBindings[slug]:undefined;
}
