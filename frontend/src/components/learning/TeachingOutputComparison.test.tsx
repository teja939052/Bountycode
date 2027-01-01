import {cleanup,render,screen} from "@testing-library/react";
import {afterEach,expect,it} from "vitest";
import TeachingOutputComparison,{firstOutputDifference} from "./TeachingOutputComparison";
afterEach(cleanup);

it("locates the first differing line and Unicode character without inventing a cause", () => {
  expect(firstOutputDifference("one\n😀abc","one\n😀axc")).toMatchObject({line:2,column:3});
  render(<TeachingOutputComparison expected={"one\n😀abc"} actual={"one\n😀axc"} exact />);
  expect(screen.getByRole("region",{name:"First output difference"})).toHaveTextContent("line 2, character 3");
  expect(screen.getByText(/not the source of the error/)).toBeInTheDocument();
});
it("distinguishes absent lines, empty output and missing characters", () => {
  expect(firstOutputDifference("one\ntwo","one")).toMatchObject({line:2,column:1,actual:"(line absent)"});
  expect(firstOutputDifference("","a")).toMatchObject({line:1,column:1,expected:'""'});
  expect(firstOutputDifference("ab","abc")).toMatchObject({line:1,column:3});
});
it("preserves Scanner spaces under exact output and handles CRLF", () => {
  const view=render(<TeachingOutputComparison expected={"3:[  Ada  ]\n"} actual={"3:[Ada]\r\n"} exact />);
  expect(screen.getByRole("region",{name:"First output difference"})).toHaveTextContent("character 4");
  view.rerender(<TeachingOutputComparison expected={"3:[  Ada  ]\n"} actual={"3:[  Ada  ]\r\n"} exact />);
  expect(screen.getByText("Observed output matches the authored example.")).toBeInTheDocument();
});
it("does not compare failed or truncated runs even when the captured prefix matches", () => {
  const view=render(<TeachingOutputComparison expected="42" actual="42" failed />);
  expect(screen.getByText(/Execution failed/)).toBeInTheDocument();
  expect(screen.queryByText(/matches the authored/)).not.toBeInTheDocument();
  view.rerender(<TeachingOutputComparison expected="42" actual="42" truncated />);
  expect(screen.getByText("Output truncated; comparison unavailable.")).toBeInTheDocument();
});
it("bounds the displayed window without missing a difference late in a long line", () => {
  const prefix="x".repeat(10000);
  const diff=firstOutputDifference(prefix+"a",prefix+"b")!;
  expect(diff.column).toBe(10001);
  expect(diff.expected.length).toBeLessThan(90);
  expect(diff.actual.length).toBeLessThan(90);
});
