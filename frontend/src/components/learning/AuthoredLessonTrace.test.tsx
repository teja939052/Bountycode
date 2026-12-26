import {describe,it,expect} from "vitest";
import {fireEvent,render,screen,within} from "@testing-library/react";
import AuthoredLessonTrace from "./AuthoredLessonTrace";
import InterviewRecall from "./InterviewRecall";
import dsa from "../../../../backend/app/data/intake/cresnel_v1/dsa_patterns_quality_01.json";
import batches from "../../../../backend/app/data/intake/cresnel_v1/batch_002_golden_cross_domain.json";

describe("source-synchronized lesson dry run",()=>{
 it("replays the actual authored sliding-window model without pretending to compile",()=>{
  const slug="dsa.sliding_window.max_sum.01";
  const source=batches.lessons.find(x=>x.base_lesson_id===slug)!.example.code!;
  render(<AuthoredLessonTrace raw={dsa.lessons[slug].example_trace} source={source}/>);
  fireEvent.click(screen.getByRole("button",{name:"Open interactive dry run"}));
  const code=screen.getByLabelText("Synchronized authored code");
  expect(code.querySelector('[aria-current="step"]')?.textContent).toContain("s=sum");
  const replay=screen.getByRole("region",{name:"Worked dry run"});
  expect(within(replay).getByText(/not recorded compiler execution/)).toBeTruthy();
  fireEvent.click(within(replay).getByRole("button",{name:"Next"}));
  expect(code.querySelector('[aria-current="step"]')?.textContent).toContain("s+=a[i]");
  fireEvent.change(within(replay).getByRole("slider"),{target:{value:"5"}});
  expect(code.querySelector('[aria-current="step"]')?.textContent).toContain("print(best)");
  fireEvent.click(within(replay).getByRole("button",{name:"Show dry-run table"}));
  expect(screen.getByRole("table")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Hide interactive dry run"}));
  expect(screen.queryByRole("region",{name:"Worked dry run"})).toBeNull();
 });
 it("rejects frames referencing non-existent lines",()=>{
  render(<AuthoredLessonTrace raw={dsa.lessons["dsa.sliding_window.max_sum.01"].example_trace} source="print(1)"/>);
  expect(screen.queryByRole("button",{name:"Open interactive dry run"})).toBeNull();
 });
 it("requires the learner's own interview explanation before reference comparison",()=>{
  render(<InterviewRecall practice={dsa.lessons["dsa.binary_search.01"].interview}/>);
  const button=screen.getByRole("button",{name:"Compare with reference explanation"}) as HTMLButtonElement;
  expect(button.disabled).toBe(true);
  fireEvent.change(screen.getByRole("textbox"),{target:{value:"The interval gets smaller."}});
  fireEvent.click(button);
  expect(screen.getByText(/strictly shrinks the interval/)).toBeTruthy();
  expect(screen.getByText(/No interview grade/)).toBeTruthy();
 });
});
