"use client";

import { useState } from "react";
import { missingDependencies, validDecomposition } from "./decompositionOrder";
import { Card, Button } from "@/components/design-system";

interface DecompositionBuilderProps {
  task: string;
  onComplete?: (result: { task: string; correct: boolean; explanation: string }) => void;
}

const DECOMP_SCENARIOS: Record<string, {
  title: string;
  problem: string;
  subtasks: { id: string; label: string; dependsOn: string[] }[];
}> = {
  split_subtasks: {
    title: "Build a website",
    problem: "You need to build a small business website. Break it into independent sub-tasks.",
    subtasks: [
      { id: "design", label: "Create visual design (colors, layout)", dependsOn: [] },
      { id: "html", label: "Write HTML structure", dependsOn: ["design"] },
      { id: "css", label: "Add CSS styling", dependsOn: ["html"] },
      { id: "js", label: "Add JavaScript interactivity", dependsOn: ["html", "css"] },
      { id: "test", label: "Test on different browsers", dependsOn: ["js"] },
      { id: "deploy", label: "Deploy to hosting", dependsOn: ["test"] },
    ],
  },
  recursive_split: {
    title: "Calculate factorial recursively",
    problem: "Break factorial(n) into recursive decomposition.",
    subtasks: [
      { id: "base", label: "Base case: factorial(0) = 1", dependsOn: [] },
      { id: "recursive", label: "Recursive step: n * factorial(n-1)", dependsOn: ["base"] },
      { id: "combine", label: "Combine base and recursive cases", dependsOn: ["recursive"] },
    ],
  },
  single_responsibility: {
    title: "Process user registration",
    problem: "Decompose user registration into single-responsibility functions.",
    subtasks: [
      { id: "validate", label: "validateInput() — check email/password format", dependsOn: [] },
      { id: "hash", label: "hashPassword() — securely hash password", dependsOn: [] },
      { id: "save", label: "saveUser() — store in database", dependsOn: ["validate", "hash"] },
      { id: "email", label: "sendWelcomeEmail() — notify user", dependsOn: ["save"] },
    ],
  },
  data_structure: {
    title: "Choose data structure for a task",
    problem: "You need to look up user profiles by username quickly. Decompose the data needs.",
    subtasks: [
      { id: "identify", label: "Identify operation: lookup by key", dependsOn: [] },
      { id: "choose", label: "Choose structure: hash map / dictionary", dependsOn: ["identify"] },
      { id: "insert", label: "Insert user: map[username] = profile", dependsOn: ["choose"] },
      { id: "lookup", label: "Lookup user: map[username]", dependsOn: ["insert"] },
    ],
  },
  independent_steps: {
    title: "Morning routine decomposition",
    problem: "Which steps can happen independently (in parallel)?",
    subtasks: [
      { id: "brush", label: "Brush teeth", dependsOn: [] },
      { id: "shower", label: "Take shower", dependsOn: [] },
      { id: "dress", label: "Get dressed", dependsOn: ["shower"] },
      { id: "breakfast", label: "Eat breakfast", dependsOn: [] },
      { id: "leave", label: "Leave for work", dependsOn: ["dress", "breakfast"] },
    ],
  },
  pipeline_decomposition: {
    title: "Data processing pipeline",
    problem: "Decompose a pipeline: clean → validate → compute → save.",
    subtasks: [
      { id: "clean", label: "cleanData() — remove invalid entries", dependsOn: [] },
      { id: "validate", label: "validateData() — check constraints", dependsOn: ["clean"] },
      { id: "compute", label: "computeStats() — calculate results", dependsOn: ["validate"] },
      { id: "save", label: "saveResults() — write output", dependsOn: ["compute"] },
    ],
  },
};

function DecompositionExercise({task,onComplete}:DecompositionBuilderProps) {
  const scenario = DECOMP_SCENARIOS[task] || DECOMP_SCENARIOS.split_subtasks;
  const [order,setOrder] = useState<string[]>([]);
  const [feedback,setFeedback] = useState("");
  const [checked,setChecked] = useState(false);
  function add(id:string) {
    if(checked || order.includes(id)) return;
    const missing = missingDependencies(scenario.subtasks,order,id);
    if(missing.length){
      const labels=missing.map(dep=>scenario.subtasks.find(t=>t.id===dep)?.label??dep);
      setFeedback("Not ready yet. First complete: "+labels.join("; "));
      return;
    }
    setOrder(previous=>[...previous,id]);
    setFeedback("");
  }
  function check(){
    if(checked)return;
    const correct=validDecomposition(scenario.subtasks,order);
    const explanation=correct?"Correct. Every task appears after its prerequisites. Independent tasks can be done in either order.":"Complete the remaining tasks in a dependency-respecting order.";
    setChecked(correct);
    setFeedback(explanation);
    onComplete?.({task,correct,explanation});
  }
  function reset(){
    setOrder([]);setChecked(false);setFeedback("");
    onComplete?.({task,correct:false,explanation:"Experiment reset. Build a new sequence."});
  }
  return <Card variant="outlined" padding="lg" className="w-full">
    <div className="mb-4">
      <h3 className="text-lg font-bold text-text-primary">{scenario.title}</h3>
      <p className="mt-2 text-base leading-7 text-text-primary">{scenario.problem}</p>
      <p className="mt-2 text-sm leading-6 text-text-secondary">A dependency means a task needs another task to finish first. Choose an action to execute it; the system explains why an action is blocked.</p>
    </div>
    <div className="space-y-2">
      {scenario.subtasks.map(t=>{
        const done=order.includes(t.id), missing=missingDependencies(scenario.subtasks,order,t.id);
        return <button key={t.id} type="button" onClick={()=>add(t.id)} disabled={checked||done} className="min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-left text-sm leading-6 text-slate-900 disabled:opacity-60">
          <span className="font-semibold">{t.label}</span>
          <span className="block text-xs text-slate-600">{done?"Completed as step "+(order.indexOf(t.id)+1):missing.length?"Needs "+missing.map(dep=>scenario.subtasks.find(x=>x.id===dep)?.label??dep).join("; "):"Ready to execute"}</span>
        </button>;
      })}
    </div>
    <div className="mt-4 rounded-lg bg-slate-50 p-3 text-slate-900">
      <h4 className="text-sm font-semibold">Your execution order ({order.length}/{scenario.subtasks.length})</h4>
      {order.length?<ol className="mt-2 list-decimal space-y-1 pl-5 text-sm">{order.map(id=><li key={id}>{scenario.subtasks.find(t=>t.id===id)?.label}</li>)}</ol>:<p className="mt-2 text-sm">No tasks executed yet.</p>}
    </div>
    <div className="mt-4 flex flex-wrap gap-2">
      <Button variant="outline" size="sm" onClick={reset}>Reset</Button>
      <Button variant="outline" size="sm" onClick={()=>{setOrder(old=>old.slice(0,-1));setFeedback("");}} disabled={checked||!order.length}>Undo last</Button>
      <Button variant="primary" size="sm" onClick={check} disabled={checked||!order.length}>Check decomposition</Button>
    </div>
    {feedback&&<p role="status" className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm leading-6 text-slate-900">{feedback}</p>}
    <p className="mt-3 text-xs text-text-secondary">Formative experiment — not a scored mastery assessment.</p>
  </Card>;
}

export const DecompositionBuilder = (props:DecompositionBuilderProps) => <DecompositionExercise key={props.task} {...props}/>;
export default DecompositionBuilder;
