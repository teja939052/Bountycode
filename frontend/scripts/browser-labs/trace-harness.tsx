import React from "react";
import {createRoot} from "react-dom/client";
import "../../src/index.css";
import PracticeExplanation from "../../src/components/learning/PracticeExplanation";
import BrowserDiagnosticReview from "../../src/components/learning/BrowserDiagnosticReview";
import {diagnoseObservation,normalizeBrowserObservation} from "../../src/utils/runtimeEvidence.mjs";
const lines=["x = 1",...Array.from({length:78},(_,i)=>"# Teaching line "+i+" — "+("long code comment ".repeat(8))),"print(x + 1)"];
const code=lines.join("\n");
const walkthrough={version:"practice-walkthrough-v1",title:"Increment example",provenance:"authored_model",execution_verified:false,
 frames:[{caption:"Set x",layout:"relation",cells:[{label:"x",value:"1"}],source_line:1},
 {caption:"Print x",layout:"relation",cells:[{label:"output",value:"2"}],source_line:80}],complexity:null,source:{language:"python",code}};
const diagnostic=diagnoseObservation(normalizeBrowserObservation({success:false,stdout:"",stderr:'File "main.py", line 3\nFile "main.py", line 2\nZeroDivisionError: division by zero',exit_code:1,execution_time:1}),"python","def f():\n    return 1/0\nf()")!;
createRoot(document.getElementById("root")!).render(<main className="mx-auto max-w-4xl min-w-0 p-3 space-y-6"><PracticeExplanation review={{selected:{id:"0",text:"One"},correct:{id:"1",text:"Two"},walkthrough}}/><BrowserDiagnosticReview diagnostic={diagnostic} code={"def f():\n    return 1/0\nf()"}/></main>);
