import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import MemoryLayout from "./MemoryLayout";

const stack = [
  { name: "a", kind: "reference" as const, object_id: "student1", value: "ref → 0x1000", address: "frame:a" },
];
const heap = [
  { id: "student1", name: "student1", class: "Student", fields: { name: "Asha" }, address: "0x1000", referencedBy: ["a"] },
  { id: "student2", name: "student2", class: "Student", fields: { name: "Ravi" }, address: "0x1004", referencedBy: [] },
];

describe("MemoryLayout Java reference lab", () => {
  it("shows aliasing when a reference is copied in local preview", async () => {
    const user = userEvent.setup();
    render(<MemoryLayout skillId="java.references" stack={stack} heap={heap} />);

    await user.click(screen.getByRole("button", { name: /Copy reference/ }));

    expect(screen.getByText("backup · reference")).toBeInTheDocument();
    expect(screen.getByText("Referenced by: a, backup")).toBeInTheDocument();
    expect(screen.getByText(/Local exploration · not saved/)).toBeInTheDocument();
  });

  it("mutates the selected heap field and keeps the interaction visible", async () => {
    const user = userEvent.setup();
    render(<MemoryLayout skillId="java.references" stack={stack} heap={heap} />);

    const fieldName = screen.getByRole("textbox", { name: "Field name" });
    await user.clear(fieldName);
    await user.type(fieldName, "name");
    await user.type(screen.getByRole("textbox", { name: "Field value" }), "Mira");
    await user.click(screen.getByRole("button", { name: /Mutate shared object/ }));

    expect(screen.getByText('{"name":"Mira"}')).toBeInTheDocument();
  });

  it("sends reference actions to the server-owned lesson runtime", async () => {
    const user = userEvent.setup();
    const onAction = vi.fn();
    render(<MemoryLayout skillId="java.references" stack={stack} heap={heap} sessionId="session-1" onAction={onAction} />);

    await user.click(screen.getByRole("button", { name: /Copy reference/ }));

    expect(onAction).toHaveBeenCalledWith("alias_reference", { source: "a", target: "backup" });
    expect(screen.getByText("Lesson runtime state")).toBeInTheDocument();
  });

  it("hydrates normalized Java variables, references, and objects in local preview", () => {
    render(
      <MemoryLayout
        skillId="java.references"
        variables={[{ name: "count", type: "int", value: 2 }, { name: "word", type: "String" }]}
        objects={[{ id: "text1", class: "String", fields: { value: "hi" }, address: "0x1000" }]}
        references={{ word: "text1" }}
      />,
    );

    expect(screen.getByText("count · int")).toBeInTheDocument();
    expect(screen.getByText("word · String")).toBeInTheDocument();
    expect(screen.getByText("ref → 0x1000")).toBeInTheDocument();
    expect(screen.getByText('{"value":"hi"}')).toBeInTheDocument();
  });
});
