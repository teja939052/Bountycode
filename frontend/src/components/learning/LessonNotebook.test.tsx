import {afterEach, expect, it, vi} from "vitest";
import {cleanup, fireEvent, render, screen} from "@testing-library/react";
import LessonNotebook from "./LessonNotebook";
afterEach(cleanup);

it("lets a learner revisit earlier chapters while the player controls progression",()=>{
  const revisit=vi.fn();
  render(<LessonNotebook domain="sql" chapters={[{title:"Discover"},{title:"Predict"},{title:"Transfer"}]} current={1} busy={false} onRevisit={revisit}><h1>Join rows</h1></LessonNotebook>);
  fireEvent.click(screen.getByRole("button",{name:"Discover"}));
  expect(revisit).toHaveBeenCalledWith(0);
  expect(screen.getByRole("button",{name:"Predict"})).toHaveAttribute("aria-current","step");
  expect(screen.getByRole("button",{name:"Transfer"})).toBeDisabled();
});

it("blocks reading navigation during a pending write and focuses the new page after navigation",()=>{
  const props={domain:"java",chapters:[{title:"Input"},{title:"Build"}],busy:true,onRevisit:vi.fn()};
  const {rerender}=render(<LessonNotebook {...props} current={1}>Lesson</LessonNotebook>);
  expect(screen.getByRole("button",{name:"Input"})).toBeDisabled();
  rerender(<LessonNotebook {...props} busy={false} current={0}><h1>Input page</h1></LessonNotebook>);
  expect(document.activeElement).toHaveTextContent("Input page");
});
