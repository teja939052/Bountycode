import { afterEach, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import LeftJoinExperiment from "./LeftJoinExperiment";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);

it("compares ON and WHERE for the LEFT JOIN teaching panel", async () => {
  render(<LeftJoinExperiment />);
  const prediction = await screen.findByRole("spinbutton", { name: "Predicted result rows" });
  const submit = screen.getByRole("button", { name: "Compare prediction" });
  expect(submit).toBeDisabled();
  expect(screen.queryByRole("region", { name: "LEFT JOIN trace" })).toBeNull();

  fireEvent.change(prediction, { target: { value: "4" } });
  fireEvent.click(submit);
  expect(screen.getByText("Correct. The result contains 4 row(s).")).toBeVisible();
  let replay = within(screen.getByRole("region", { name: "LEFT JOIN trace" }));
  expect(replay.getByText("1 | NULL")).toBeVisible();
  fireEvent.click(replay.getByRole("button", { name: "Next" }));
  expect(replay.getByText("L2 / R2")).toBeVisible();
  expect(replay.getByText("L2 / R3")).toBeVisible();

  fireEvent.change(screen.getByLabelText("Filter placement"), { target: { value: "WHERE" } });
  expect(screen.queryByRole("region", { name: "LEFT JOIN trace" })).toBeNull();
  fireEvent.change(prediction, { target: { value: "2" } });
  fireEvent.click(submit);
  expect(screen.getByText("Correct. The result contains 2 row(s).")).toBeVisible();
  replay = within(screen.getByRole("region", { name: "LEFT JOIN trace" }));
  expect(replay.getByText("1 | 1")).toBeVisible();
  fireEvent.change(replay.getByRole("slider"), { target: { value: "3" } });
  expect(replay.getByText(/Remove 2 row\(s\)/)).toBeVisible();
  expect(replay.queryByText("1 | 1")).toBeNull();
  expect(replay.queryByText("3 | NULL")).toBeNull();
});

it("recomputes after input edits and preserves the invalid fixture for correction", async () => {
  render(<LeftJoinExperiment />);
  const rightKeys = await screen.findByLabelText("Right keys");
  const prediction = screen.getByRole("spinbutton", { name: "Predicted result rows" });
  const submit = screen.getByRole("button", { name: "Compare prediction" });
  fireEvent.change(rightKeys, { target: { value: "oops" } });
  fireEvent.change(prediction, { target: { value: "3" } });
  fireEvent.click(submit);
  expect(screen.getByRole("alert")).toHaveTextContent("whole numbers");
  expect(rightKeys).toHaveValue("oops");
  fireEvent.change(rightKeys, { target: { value: "" } });
  fireEvent.click(submit);
  expect(screen.getByText("Correct. The result contains 3 row(s).")).toBeVisible();
  fireEvent.change(screen.getByLabelText("Left keys"), { target: { value: "" } });
  expect(screen.queryByRole("region", { name: "LEFT JOIN trace" })).toBeNull();
  fireEvent.change(prediction, { target: { value: "0" } });
  fireEvent.click(submit);
  expect(screen.getByText("Correct. The result contains 0 row(s).")).toBeVisible();
});

it("keeps the worked contrast off other SQL skills", () => {
  const { container } = render(<ConceptExperiment skill="sql.inner_join" />);
  expect(container.firstChild).toBeNull();
});
