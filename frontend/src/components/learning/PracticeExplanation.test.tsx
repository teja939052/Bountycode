import {render,screen,fireEvent,cleanup} from "@testing-library/react";
import {afterEach,expect,it} from "vitest";
import PracticeExplanation from "./PracticeExplanation";
import type {PracticeReview} from "../../services/api/releasedPractice";
afterEach(cleanup);
const walkthrough=(title:string,start:string,end:string)=>({
 version:"practice-walkthrough-v1",title,provenance:"authored_model",execution_verified:false,
 frames:[{caption:start,layout:"relation",cells:[{label:"x",value:"1"}]},
 {caption:end,layout:"relation",cells:[{label:"x",value:"2"}]}],complexity:null
});
it("replays a returned reviewed solution and resets the timeline on approach change",()=>{
 const review:PracticeReview={selected:{id:"0",text:"One"},correct:{id:"1",text:"Two"},
 walkthrough:walkthrough("First method","Inspect inputs","Add one"),
 optimized_walkthrough:walkthrough("Second method","Use known value","Return result")};
 const {rerender}=render(<PracticeExplanation/>);
 expect(screen.queryByLabelText("Worked dry run")).toBeNull();
 rerender(<PracticeExplanation review={review}/>);
 expect(screen.getByRole("heading",{name:"First method"})).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Frame 2 of 2")).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:/Optimized approach/}));
 expect(screen.getByRole("heading",{name:"Second method"})).toBeTruthy();
 expect(screen.getByText("Frame 1 of 2")).toBeTruthy();
 expect(screen.getByText(/not recorded compiler execution/)).toBeTruthy();
});

it("supports a one-case post-answer prediction without claiming transfer coverage",()=>{
 const step={state:[{label:"x",value:"1"}],next_state:[{label:"x",value:"2"}],
  prompt:"What follows?",options:["One","Two"],correct_index:1,explanation:"Add one."};
 render(<PracticeExplanation lab={{version:"guided-trace-v1",title:"Increment",goal:"Inspect the result",
  scenarios:[{label:"Original",setup:"Initial state",steps:[step]}]}}/>);
 fireEvent.click(screen.getByRole("button",{name:"Predict and explore"}));
 expect(screen.queryByRole("group",{name:"Choose a scenario"})).toBeNull();
 expect(screen.getByText(/WORKED CASE/)).toBeTruthy();
 fireEvent.click(screen.getByRole("radio",{name:"One"}));
 fireEvent.click(screen.getByRole("button",{name:"Reveal what happens"}));
 expect(screen.getByText("Correct: Two")).toBeTruthy();
 expect(screen.getByText(/fresh question independently/)).toBeTruthy();
 expect(screen.getByText(/do not award XP/)).toBeTruthy();
});
