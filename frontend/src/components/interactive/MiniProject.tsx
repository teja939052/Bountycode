import { useState, useEffect, useCallback } from "react";

import { Play, Check, Trophy, Zap } from "lucide-react";
import api from "../../services/api";

type MiniProjectLesson = {
  id: string;
  title: string;
  description: string;
  requirements: string[];
  codeTemplate: string;
  language: "python" | "javascript" | "java" | "cpp";
  testCases?: Array<{ input: string; expectedOutput: string }>;
  hint?: string;
  onCompleteCallback?: () => void;
};

interface MiniProjectState {
  isRunning: boolean;
  executionResult: string | null;
  executionError: string | null;
  testResults: Array<{ passed: boolean; output: string }>;
  isSubmitted: boolean;
  attempts: number;
}

export function MiniProjectLesson({
  lesson,
  onComplete,
}: {
  lesson: MiniProjectLesson;
  onComplete: (progress: {
    id: string;
    isCompleted: boolean;
    xpEarned: number;
  }) => void;
}) {
  const [state, setState] = useState<MiniProjectState>({
    isRunning: false,
    executionResult: null,
    executionError: null,
    testResults: [],
    isSubmitted: false,
    attempts: 0,
  });

  const [editCode, setEditCode] = useState(lesson.codeTemplate);

  // Formative public examples only; real completion requires an owned assessment.
  const runCode = useCallback(async () => {
    if(state.isRunning)return;
    setState(prev=>({...prev,isRunning:true,executionResult:null,executionError:null,testResults:[],isSubmitted:false}));
    try{
      const examples=lesson.testCases || [];
      const results:MiniProjectState["testResults"]=[];
      let output="";
      if(examples.length){
        for(const tc of examples){
          const res=await api.compiler.executeCode({code:editCode,language:lesson.language,stdin:tc.input});
          output=res.output || "";
          results.push({passed:res.success===true && output.trim()===tc.expectedOutput.trim(),output:res.success?output:(res.error||output||"Execution failed")});
        }
      }else{
        const res=await api.compiler.executeCode({code:editCode,language:lesson.language});
        if(!res.success)throw Error(res.error||"Execution failed");
        output=res.output||"";
      }
      setState(prev=>({...prev,isRunning:false,executionResult:output,testResults:results,isSubmitted:true}));
    }catch(err){setState(prev=>({...prev,isRunning:false,executionError:err instanceof Error?err.message:"Execution failed",testResults:[],isSubmitted:false}))}
  },[editCode,lesson,state.isRunning]);
  const allTestsPass=state.testResults.length>0 && state.testResults.every(t=>t.passed);
  const submitProject=useCallback(()=>{
    if(!allTestsPass)return;
    // Report exploration status, never verified completion or XP.
    onComplete({id:lesson.id,isCompleted:false,xpEarned:0});
  },[allTestsPass,onComplete,lesson.id]);

  return (
    <div className="p-6 bg-[var(--pp-surface)] border border-[var(--pp-border)] rounded-2xl shadow-soft-lg">
      <div className="flex items-center gap-3 mb-6">
        <div className="w-10 h-10 rounded-[10px] bg-primary-soft flex items-center justify-center">
          <Trophy size={20} className="text-gold" />
        </div>
        <div>
          <h2 className="font-medium text-text-primary">{lesson.title}</h2>
          <p className="text-text-muted text-sm">{lesson.description}</p>
        </div>
      </div>

      <div className="mb-6">
        <div className="flex items-center gap-2 text-xs text-text-muted mb-2">
          <span>Language:</span>
          <span className="font-mono text-primary">{lesson.language.toUpperCase()}</span>
        </div>
        <textarea
          value={editCode}
          disabled={state.isRunning} onChange={(e) => {setEditCode(e.target.value);setState(prev=>({...prev,testResults:[],isSubmitted:false,executionResult:null}))}}
          className="w-full rounded-xl border border-border p-4 font-mono text-sm text-text-primary bg-surface-2 resize-none focus:outline-none focus:ring-2 focus:ring-primary/20 min-h-[200px]"
        />
      </div>

      <div className="mb-4">
        <button
          onClick={runCode}
          disabled={state.isRunning}
          className="flex-1 px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {state.isRunning ? "Running..." : "▶ Run Code"}
        </button>
      </div>

      {/* Execution Results */}
      {(state.executionResult !== null || state.executionError !== null) && (
        <div className={`mb-4 p-4 rounded-xl border-t-4 ${
          state.executionError
            ? "bg-error/10 border border-error/20 text-error"
            : state.isRunning
            ? "bg-primary/20 border border-primary text-primary"
            : ""
        }`}>
          {state.executionError && <p className="text-error text-sm mb-2">⚠ {state.executionError}</p>}
          {state.executionResult && <p className="font-mono text-sm line-clamp-3">{state.executionResult}</p>}
        </div>
      )}

      {/* Test Results */}
      {lesson.testCases && state.testResults.length > 0 && (
        <div className="mb-4">
          <p className="text-text-muted text-sm mb-2">Test Results:</p>
          <div className="grid grid-cols-2 gap-2">
            {state.testResults.map((result, i) => (
              <div key={i} className={result.passed ? "bg-success/10 border border-success/20 text-success" : "bg-error/10 border border-error/20 text-error"}>
                <span className="font-medium">{result.passed ? "✅ Pass" : "❌ Fail"}</span>
                <span className="text-xs ml-2">{result.output.substring(0, 50)}{result.output.length > 50 ? "..." : ""}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Requirements */}
      {lesson.requirements && (
        <div className="mb-4">
          <p className="text-text-muted text-sm mb-2">Requirements:</p>
          <ul className="list-disc list-inside text-text-muted space-y-1">
            {lesson.requirements.map((req, i) => (
              <li key={i} className="text-sm">
                {req}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Action Buttons */}
      <div className="mt-6 flex gap-3">
        {state.isSubmitted ? (
          <>
            <button
              onClick={submitProject}
              disabled={!allTestsPass}
              className="flex-1 px-4 py-2 rounded-xl bg-success text-white text-sm font-medium hover:bg-success/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Finish example practice (no mastery)
            </button>
            {!allTestsPass && (
              <button
                onClick={() => setState((prev) => ({ ...prev, isSubmitted: false }))}
                className="flex-1 px-4 py-2 rounded-xl bg-surface-2 border border-border text-text-primary text-sm font-medium hover:bg-surface-100 transition-colors mt-2"
              >
                ↺ Revise & Resubmit
              </button>
            )}
          </>
        ) : (
          <>
            <button
              onClick={runCode}
              className="flex-1 px-4 py-2 rounded-xl bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors"
            >
              ▶ Run Code
            </button>
            {lesson.hint && (
              <button
                onClick={() => alert(lesson.hint)}
                className="flex-1 px-4 py-2 rounded-xl bg-primary-soft text-primary/80 text-sm font-medium hover:bg-primary/90 transition-colors mt-2"
              >
                💡 Hint
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}