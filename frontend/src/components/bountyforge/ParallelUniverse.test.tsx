import { fireEvent, render, screen } from "@testing-library/react";
import { buildCompilerVisualTrace } from "../../services/compilerVisualization";
import ParallelUniverse from "./ParallelUniverse";

describe("ParallelUniverse", () => {
  it("replays the static boundary correction side by side", () => {
    const trace = buildCompilerVisualTrace({
      language: "cpp",
      source: [
        "int main() {",
        "  int arr[] = {10, 20};",
        "  int n = 2;",
        "  for (int i = 0; i <= n; i++) {",
        "    cout << arr[i] << endl;",
        "  }",
        "}",
      ].join("\n"),
    });

    render(<ParallelUniverse trace={trace} />);

    expect(screen.getByText(/Parallel Universe/)).toBeInTheDocument();
    const next = screen.getByRole("button", { name: "Next correction frame" });
    fireEvent.click(next);
    fireEvent.click(next);
    fireEvent.click(next);
    fireEvent.click(next);
    expect(screen.getByText(/modeled memory boundary crossed/i)).toBeInTheDocument();
    expect(screen.getByText("Modeled accesses stay in bounds")).toBeInTheDocument();
    expect(screen.getByText(/static-analysis evidence/)).toBeInTheDocument();
  });
});
