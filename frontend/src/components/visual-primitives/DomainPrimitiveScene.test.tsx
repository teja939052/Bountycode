// @vitest-environment jsdom
import {afterEach,describe,it,expect,vi} from "vitest";
import {cleanup,render,fireEvent,screen} from "@testing-library/react";
import DomainPrimitiveScene from "./DomainPrimitiveScene";
import {accumulator,direction} from "../learning/foundation-labs/beginnerQuizLabs";
import {initialValues} from "../learning/foundation-labs/contracts";
afterEach(cleanup);
describe("composed domain primitives",()=>{
 it("uses the actual trace to drive all three primitives, and only commits the total at the snapshot boundary",()=>{
  const f=accumulator.trace(initialValues(accumulator)),common={kind:"accumulator" as const,before:f[0],after:f[1],choice:"3",onChoose:vi.fn(),ghost:null};
  const {container,rerender}=render(<DomainPrimitiveScene {...common} phase={.3} prediction={f[1].prediction}/>);
  expect(container.querySelector('[data-primitive="pointer-cursor"]')).not.toBeNull();
  expect(container.querySelector('[data-primitive="flying-token"]')).not.toBeNull();
  expect(container.querySelector('[data-cell="Total"] title')?.textContent).toBe("Total: 0");
  rerender(<DomainPrimitiveScene {...common} phase={1} prediction={f[1].prediction}/>);
  expect(container.querySelector('[data-cell="Total"] title')?.textContent).toBe("Total: 3");
  rerender(<DomainPrimitiveScene {...common} phase={0} prediction={f[1].prediction}/>);
  expect(container.querySelector('[data-cell="Total"] title')?.textContent).toBe("Total: 0");
 });
 it("allows direct memory-slot selection without needing a future frame",()=>{
  const f=direction.trace(initialValues(direction)),onChoose=vi.fn();
  render(<DomainPrimitiveScene kind="memory" before={f[0]} after={f[0]} phase={0} pending={f[1].prediction} choice={null} ghost={null} onChoose={onChoose}/>);
  fireEvent.click(screen.getByRole("button",{name:"Select slot b"}));expect(onChoose).toHaveBeenCalledWith("b");
 });
});
