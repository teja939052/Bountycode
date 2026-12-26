import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { buildCompilerVisualTrace } from "../../services/compilerVisualization";
import { missionApi } from "../../services/api/missions";
import { srsApi } from "../../services/api/srs";
import LearningBridge from "./LearningBridge";

vi.mock("../../services/api/missions", () => ({ missionApi: { listRepairMissions: vi.fn() } }));
vi.mock("../../services/api/srs", () => ({ srsApi: { getDue: vi.fn() } }));

describe("LearningBridge", () => {
  it("reads canonical repair and review state without writing mastery", async () => {
    vi.mocked(missionApi.listRepairMissions).mockResolvedValue({ missions: [{ mission_id: "repair-1", skill_id: "dsa.arrays", title: "Repair array boundaries", description: "Review the exclusive upper bound." }], verified_retest_enabled: false });
    vi.mocked(srsApi.getDue).mockResolvedValue({ cards: [{ concept_id: "arrays" }] });
    const trace = buildCompilerVisualTrace({ language: "cpp", source: "int a[] = {1, 2};\nfor (int i = 0; i <= 2; i++) {\n  cout << a[i];\n}" });

    render(<MemoryRouter><LearningBridge trace={trace} authenticated /></MemoryRouter>);

    expect(await screen.findByText("Learning bridge · canonical state")).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Open independent retest path" })).toHaveAttribute("href", "/repair/dsa.arrays?mission=repair-1");
    expect(screen.getByText("1 review due")).toBeInTheDocument();
    expect(screen.getByText(/visual lens cannot close this mission/i)).toBeInTheDocument();
    await waitFor(() => expect(missionApi.listRepairMissions).toHaveBeenCalledTimes(1));
    expect(missionApi.listRepairMissions).not.toHaveBeenCalledWith(expect.objectContaining({ mastery: expect.anything() }));
  });
});
