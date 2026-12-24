import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ReferenceSourceReview from "./ReferenceSourceReview";
import RevisionDatasetView from "./RevisionDatasetView";

vi.mock("./CodeTracer",()=>({default:({language,allowObservation}:{language:string;allowObservation:boolean})=><p>{language} inspection, runtime {String(allowObservation)}</p>}));
afterEach(cleanup);

it("renders real question relational rows rather than raw JSON alone",()=>{
 render(<RevisionDatasetView dataset={{id:"example",tables:{STUDENT:{columns:["SID","Name"],rows:[[1,"Ravi"],[2,"Priya"]]}}}}/>);
 expect(screen.getByRole("table",{name:"STUDENT"})).toBeVisible();
 expect(screen.getByRole("columnheader",{name:"SID"})).toBeVisible();
 expect(screen.getByRole("cell",{name:"Priya"})).toBeVisible();
});

it("lets the student switch existing reference source maps without allowing runtime execution",async()=>{
 render(<ReferenceSourceReview answer={{id:"fixture",version:"1",answer:"Example",answer_key:"",explanation:"",reference_code:"",
 reference_implementations:{python:"print(1)",java:"class Main {}"},reference_analysis:{python:{source:"static_ast"},java:{source:"static_lexical"}}}}/>);
 expect(screen.queryByText("python inspection, runtime false")).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Explore reference source structure"}));
 expect(await screen.findByText("python inspection, runtime false")).toBeVisible();
 fireEvent.click(screen.getByRole("button",{name:"Java"}));
 expect(await screen.findByText("java inspection, runtime false")).toBeVisible();
});

it("renders exact example arrays and keeps complex input verbatim",async()=>{
 const {default:Example}=await import("./RevisionExampleView");
 render(<Example example={{input_display:"[4,4,2,3]",output_display:"3"}}/>);
 expect(screen.getByLabelText("Input")).toBeVisible();
 expect(screen.getByText("Expected output")).toBeVisible();
 expect(screen.getByText("3",{selector:"pre"})).toBeVisible();
 cleanup();
 render(<Example example={{input_display:"[1,2,3], k=2",output_display:"[2,3,1]"}}/>);
 expect(screen.getByText("[1,2,3], k=2")).toBeVisible();
 expect(screen.getByLabelText("Expected output")).toBeVisible();
});

it("navigates original explanation text without dropping or inventing source content",async()=>{
 const {default:Reader,sourceSegments}=await import("./SourceExplanationReader");
 const text="Divide by 3.5 first. Then compare the result. Preserve the original decimal.";
 expect(sourceSegments(text).join("")).toBe(text);
 render(<Reader text={text}/>);
 expect(screen.getByText("Divide by 3.5 first.")).toBeVisible();
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Then compare the result.")).toBeVisible();
 fireEvent.click(screen.getByRole("button",{name:"Read all"}));
 expect(screen.getByText(text)).toBeVisible();
});

it("animates source explanation at reading speed and stops when switching to full text",async()=>{
 const {default:Reader}=await import("./SourceExplanationReader");
 const {act}=await import("@testing-library/react");
 vi.useFakeTimers();
 try{
  render(<Reader text="First compare the values. Then identify the result."/>);
  fireEvent.click(screen.getByRole("button",{name:"Play"}));
  act(()=>vi.advanceTimersByTime(1500));
  expect(screen.getByText("Then identify the result.")).toBeVisible();
  expect(screen.getByRole("button",{name:"Replay"})).toBeVisible();
  fireEvent.click(screen.getByRole("button",{name:"Replay"}));
  fireEvent.click(screen.getByRole("button",{name:"Read all"}));
  act(()=>vi.advanceTimersByTime(5000));
  expect(screen.getByText("First compare the values. Then identify the result.")).toBeVisible();
 }finally{vi.useRealTimers();}
});
it("shows literal question values without deriving an answer",async()=>{
 const {default:Inline}=await import("./SourceInlineVisual");
 render(<Inline text="Find the next value: 4, 8, 12."/>);
 expect(screen.getByLabelText("Values from the source")).toBeVisible();
 expect(screen.getByText("12",{exact:true})).toBeVisible();
 expect(screen.queryByText("16",{exact:true})).toBeNull();
});

it("compares the learner choice with the exact source key without grading",async()=>{
 const {default:Compare}=await import("./SourceChoiceCompare");
 render(<Compare options={[{id:"B",text:"Two"},{id:"A",text:"One"}]} selected="B" answerKey="A" answerText="One"/>);
 expect(screen.getByText("Source answer")).toBeVisible();
 expect(screen.getByText("Your choice")).toBeVisible();
 expect(screen.getByText(/no independent grade/)).toBeVisible();
});
