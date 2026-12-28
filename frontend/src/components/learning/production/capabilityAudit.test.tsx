import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { CapabilityAuditPanel, auditLessonCapabilities } from "./capabilityAudit";

function mediaQuery(matches = false): MediaQueryList {
  return {
    matches,
    media: "(prefers-reduced-motion: reduce)",
    onchange: null,
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
    addListener: () => undefined,
    removeListener: () => undefined,
    dispatchEvent: () => true,
  } as MediaQueryList;
}

describe("browser lesson capability audit", () => {
  it("separates registered and unsupported requested engines without executing them", () => {
    const report = auditLessonCapabilities(["bfs", "studio_java_dispatch_v1", "missing_engine"], {
      registeredEngineIds: ["java_dispatch"],
      matchMedia: () => mediaQuery(),
    });

    expect(report.engineChecks).toEqual([
      expect.objectContaining({ requestedId: "bfs", canonicalId: "bfs", registered: true, source: "studio-registry" }),
      expect.objectContaining({ requestedId: "studio_java_dispatch_v1", canonicalId: "java_dispatch", registered: true, source: "studio-registry" }),
      expect.objectContaining({ requestedId: "missing_engine", registered: false, source: "none" }),
    ]);
    expect(report.registeredEngineIds).toEqual(["bfs", "studio_java_dispatch_v1"]);
    expect(report.unsupportedEngineIds).toEqual(["missing_engine"]);
    expect(report.scope.executionPerformed).toBe(false);
    expect(report.scope.publicationChanged).toBe(false);
  });

  it("detects reduced-motion updates and the accessible seek/playback contract", () => {
    const root = document.createElement("section");
    root.setAttribute("data-reduced-motion", "true");
    root.innerHTML = `
      <nav aria-label="Trace playback">
        <label for="seek">Seek trace frame</label>
        <input id="seek" type="range" min="0" max="2" value="0" />
        <button type="button">Play</button>
        <button type="button">Reset</button>
        <span aria-live="polite">Frame 1 of 3</span>
      </nav>
    `;
    document.body.appendChild(root);

    const report = auditLessonCapabilities(["bfs"], { root, matchMedia: () => mediaQuery(true) });

    expect(report.reducedMotion).toMatchObject({ contractPresent: true, liveUpdatesPresent: true, renderedSurfaceSignal: true, preferred: true, status: "present" });
    expect(report.accessiblePlayback).toMatchObject({ contractPresent: true, seekControlNamed: true, namedButtonCount: 2, status: "present" });
    expect(report.reviewReady).toBe(true);
  });

  it("reports missing contracts instead of implying readiness", () => {
    const root = document.createElement("section");
    root.innerHTML = `<div aria-label="Simulation playback controls"><button type="button">Play</button></div>`;

    const report = auditLessonCapabilities(["unsupported"], { root, matchMedia: () => { throw new Error("matchMedia unavailable"); } });

    expect(report.reducedMotion.status).toBe("missing");
    expect(report.accessiblePlayback.status).toBe("missing");
    expect(report.reviewReady).toBe(false);
    expect(report.accessiblePlayback.issues).toContain("Playback has no seek range control.");
  });

  it("renders an explicit non-publication audit summary", () => {
    const report = auditLessonCapabilities(["bfs"], { matchMedia: () => mediaQuery() });
    render(<CapabilityAuditPanel report={report} />);

    expect(screen.getByRole("region", { name: "Lesson capability audit" })).toBeInTheDocument();
    expect(screen.getByText("Execution performed: no")).toBeInTheDocument();
    expect(screen.getByText("Publication changed: no")).toBeInTheDocument();
  });
});
