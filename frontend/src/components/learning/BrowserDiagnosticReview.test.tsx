import {render,screen,fireEvent,cleanup} from "@testing-library/react";
import {afterEach,expect,it,vi} from "vitest";
import BrowserDiagnosticReview from "./BrowserDiagnosticReview";
import {diagnoseObservation,normalizeBrowserObservation} from "../../utils/runtimeEvidence.mjs";
afterEach(cleanup);
it("follows reported frames and jumps to the current source without asserting a root cause",()=>{
 const code="def f():\n    return 1/0\nf()";
 const result=normalizeBrowserObservation({success:false,stdout:"",stderr:'File "main.py", line 3\nFile "main.py", line 2\nZeroDivisionError: division by zero',exit_code:1,execution_time:1});
 const diagnostic=diagnoseObservation(result,"python",code)!;
 const jump=vi.fn();
 render(<BrowserDiagnosticReview diagnostic={diagnostic} code={code} onJump={jump}/>);
 expect(screen.getByLabelText("Source near reported location").querySelector('[aria-current="step"]')?.textContent).toContain("return 1/0");
 fireEvent.click(screen.getByRole("button",{name:"Line 3"}));
 fireEvent.click(screen.getByRole("button",{name:"Inspect this line in the editor"}));
 expect(jump).toHaveBeenCalledWith(3,1);
 expect(screen.getByText(/Not a verified root cause/)).toBeTruthy();
});
it("does not invent an editor location",()=>{
 const code="print(1)";
 const diagnostic=diagnoseObservation(normalizeBrowserObservation({success:false,stdout:"",stderr:"runtime failed",exit_code:1,execution_time:1}),"python",code)!;
 render(<BrowserDiagnosticReview diagnostic={diagnostic} code={code} onJump={vi.fn()}/>);
 expect(screen.getByText(/did not report a location/)).toBeTruthy();
 expect(screen.queryByRole("button",{name:"Inspect this line in the editor"})).toBeNull();
});
