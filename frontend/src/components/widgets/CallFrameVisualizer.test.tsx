import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import CallFrameVisualizer from "./CallFrameVisualizer";

describe("CallFrameVisualizer", () => {
  it("renders parameters and locals from the current runtime stack", () => {
    render(
      <CallFrameVisualizer
        frames={[
          { frame_id: "main:0", function: "main", locals: { value: 3 } },
          {
            frame_id: "doubleValue:1",
            function: "doubleValue",
            params: { number: 3 },
            locals: { result: 6 },
            return_address: 2,
          },
        ]}
        event={{ kind: "method_entry", function: "doubleValue", frame_id: "doubleValue:1" }}
      />,
    );

    expect(screen.getByTestId("call-frame-count")).toHaveTextContent("2 frames");
    expect(screen.getByTestId("method-entry-event")).toHaveTextContent("doubleValue");
    expect(screen.getAllByTestId("stack-frame")).toHaveLength(2);
    const variableBoxes = screen.getAllByTestId("variable-box");
    expect(variableBoxes.some((box) => box.getAttribute("data-name") === "number")).toBe(true);
    expect(variableBoxes.some((box) => box.getAttribute("data-name") === "result")).toBe(true);
  });

  it("shows frame removal and return value from a return event", () => {
    render(
      <CallFrameVisualizer
        frames={[{ frame_id: "main:0", function: "main", locals: { answer: 6 } }]}
        event={{
          kind: "method_return",
          function: "doubleValue",
          frame_id: "doubleValue:1",
          return_value: 6,
          frame_removed: true,
        }}
      />,
    );

    expect(screen.getByTestId("frame-removal-event")).toHaveTextContent("returned 6");
    expect(screen.getByTestId("frame-removal-event")).toHaveTextContent("frame was removed");
    expect(screen.getAllByTestId("stack-frame")).toHaveLength(1);
    expect(screen.getByTestId("stack-frame")).toHaveAttribute("data-function", "main");
  });

  it("does not invent a stack when the runtime has not emitted one", () => {
    render(<CallFrameVisualizer />);

    expect(screen.getByTestId("call-frame-empty")).toHaveTextContent("No call-frame state");
    expect(screen.queryAllByTestId("stack-frame")).toHaveLength(0);
  });
});
