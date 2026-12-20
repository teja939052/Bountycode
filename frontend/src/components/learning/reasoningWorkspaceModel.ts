export const reasoningPrompts={
 trace:{first:"Record the initial values and the statement or condition evaluated first.",second:"Write the next state changes in execution order, then predict the answer."},
 bits:{first:"State the register width, signedness and operation from the question.",second:"Write the relevant binary digits or mask and derive the result."},
 collection:{first:"Sketch the initial elements, indices, links or queue positions.",second:"Track the affected positions in order; distinguish stored values from indices."},
 call:{first:"Write the argument-to-parameter bindings and which variables belong to each call.",second:"Follow local updates and return values; distinguish returned values from printed output."},
 verify:{first:"State the expected behavior, including the relevant boundary or failure condition.",second:"Compare the observed or proposed behavior against that expectation."},
 contract:{first:"Identify the exact input, required output and any stated constraints.",second:"Explain which result satisfies the contract, including the relevant edge case."},
 decompose:{first:"Identify the distinct responsibilities or subproblems.",second:"Describe their inputs, outputs and dependencies before choosing the answer."},
 pattern:{first:"Name the structural property of the input that could support a method.",second:"Explain how that property changes the search or computation; check a counterexample."},
 plan:{first:"State the initial state and the goal.",second:"List a precise sequence of steps that reaches the goal or explain why a proposed sequence fails."},
 proof:{first:"State the claim and its assumptions.",second:"Give the logical reason, invariant or counterexample that establishes the conclusion."},
 cost:{first:"Identify the size parameter and the operation being counted.",second:"Count operations or storage under the stated assumptions and compare the alternatives."},
 transfer:{first:"Map the real-world quantities to abstract inputs, states or relationships.",second:"Explain the resulting operation or algorithm and how its output maps back."},
 explain:{first:"State the contract or claim in your own words.",second:"Support it with a concrete example, boundary case or reason that can be checked."},
 memory:{first:"Identify the objects, their lifetimes, relevant addresses or capacities.",second:"Trace which object changes or which access is permitted; distinguish aliases from copies."},
 invariant:{first:"State what information is retained after the processed part of the input.",second:"Trace the next update and explain why the retained information still answers the question."}
} as const;
export type ReasoningMode=keyof typeof reasoningPrompts;
export function workspaceAllowed(enabled:boolean,stepType:string,phase:string,optionCount:number):boolean{
 return enabled&&phase==="learn"&&(stepType==="practice"||stepType==="interactive"||stepType==="debug_choice"||stepType==="api_scenario")&&optionCount>=2;
}
export function canRevealChoices(first:string,second:string):boolean{return first.trim().length>0&&second.trim().length>0}
export const reflectionChoices=["I misread the requirement or convention","I lost track of a value or state","I applied a rule without checking its conditions","I overlooked an edge case","My reasoning was incomplete or I am unsure"] as const;
