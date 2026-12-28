import type { CSSProperties } from "react";
import { registry } from "../studio/registry.js";

export type CapabilityStatus = "present" | "missing" | "environment-only";

export type EngineCapability = {
  requestedId: string;
  canonicalId: string | null;
  registered: boolean;
  source: "studio-registry" | "provided-registry" | "none";
  reason?: string;
};

export type ReducedMotionCapability = {
  contractPresent: boolean;
  liveUpdatesPresent: boolean;
  renderedSurfaceSignal: boolean | null;
  preferred: boolean | null;
  status: CapabilityStatus;
  notes: string[];
};

export type AccessiblePlaybackCapability = {
  contractPresent: boolean;
  controlContainerPresent: boolean;
  seekControlPresent: boolean;
  seekControlNamed: boolean;
  namedButtonCount: number;
  statusRegionPresent: boolean;
  status: CapabilityStatus;
  issues: string[];
};

export type CapabilityAuditReport = {
  engineChecks: EngineCapability[];
  registeredEngineIds: string[];
  unsupportedEngineIds: string[];
  reducedMotion: ReducedMotionCapability;
  accessiblePlayback: AccessiblePlaybackCapability;
  reviewReady: boolean;
  scope: {
    executionPerformed: false;
    publicationChanged: false;
    note: string;
  };
};

export type MatchMediaLike = (query: string) => MediaQueryList;

export type CapabilityAuditOptions = {
  /** Actual lesson surface to inspect. Omit to audit only browser capability support. */
  root?: ParentNode | null;
  /** Injected in tests or by an embedding browser shell. */
  matchMedia?: MatchMediaLike;
  /** Additional engine IDs owned by a runtime registry outside Studio. */
  registeredEngineIds?: readonly string[];
};

const REDUCED_MOTION_QUERY = "(prefers-reduced-motion: reduce)";
const PLAYBACK_SELECTOR = "[data-playback-controls], [aria-label*='playback' i], [aria-label*='simulation playback' i]";

function cleanId(value: string): string {
  return value.trim();
}

function studioFamilyId(value: string): string | null {
  const id = cleanId(value);
  if (!id.startsWith("studio_") || !id.endsWith("_v1")) return null;
  const family = id.slice("studio_".length, -"_v1".length);
  return Object.prototype.hasOwnProperty.call(registry, family) ? family : null;
}

function canonicalId(value: string): string | null {
  const id = cleanId(value);
  if (!id) return null;
  return studioFamilyId(id) ?? id;
}

function asElement(value: ParentNode | null | undefined): Element | null {
  return value && typeof (value as Element).matches === "function" ? (value as Element) : null;
}

function queryWithin(root: ParentNode, selector: string): Element[] {
  return Array.from(root.querySelectorAll(selector));
}

function hasAccessibleName(element: Element, root: ParentNode): boolean {
  const ariaLabel = element.getAttribute("aria-label")?.trim();
  if (ariaLabel) return true;

  const labelledBy = element.getAttribute("aria-labelledby")?.trim();
  if (labelledBy) {
    const labels = labelledBy
      .split(/\s+/)
      .map((id) => queryWithin(root, `[id="${id.replace(/"/g, "\\\"")}"]`)[0])
      .filter(Boolean)
      .map((label) => label?.textContent?.trim() ?? "");
    if (labels.some(Boolean)) return true;
  }

  if (element.tagName.toLowerCase() === "button" && element.textContent?.trim()) return true;

  const id = element.getAttribute("id");
  if (id && queryWithin(root, "label").some((label) => label.getAttribute("for") === id)) return true;
  if (queryWithin(root, "label").some((label) => label.contains(element))) return true;
  return false;
}

function findPlaybackContainer(root: ParentNode): Element | null {
  const current = asElement(root);
  if (current?.matches(PLAYBACK_SELECTOR)) return current;
  return queryWithin(root, PLAYBACK_SELECTOR)[0] ?? null;
}

function inspectReducedMotion(root: ParentNode | null | undefined, matchMedia?: MatchMediaLike): ReducedMotionCapability {
  const notes: string[] = [];
  const resolvedMatchMedia = matchMedia ?? (typeof window !== "undefined" && typeof window.matchMedia === "function" ? window.matchMedia.bind(window) : undefined);
  let mediaQuery: MediaQueryList | null = null;

  if (resolvedMatchMedia) {
    try {
      mediaQuery = resolvedMatchMedia(REDUCED_MOTION_QUERY);
    } catch {
      notes.push("The browser rejected the reduced-motion media query.");
    }
  }

  const contractPresent = Boolean(mediaQuery && typeof mediaQuery.matches === "boolean");
  const liveUpdatesPresent = Boolean(mediaQuery && (typeof mediaQuery.addEventListener === "function" || typeof mediaQuery.addListener === "function"));
  const renderedSignal = root
    ? Boolean((asElement(root)?.hasAttribute("data-reduced-motion") ?? false) || queryWithin(root, "[data-reduced-motion]").length > 0)
    : null;

  if (!contractPresent) notes.push("prefers-reduced-motion is not available in this browser context.");
  else if (!liveUpdatesPresent) notes.push("The preference can be read, but this browser context does not expose a change listener.");
  if (root && !renderedSignal) notes.push("The inspected lesson surface does not expose a data-reduced-motion state marker.");
  if (!root) notes.push("No rendered lesson surface was supplied; only browser support was inspected.");

  return {
    contractPresent,
    liveUpdatesPresent,
    renderedSurfaceSignal: renderedSignal,
    preferred: mediaQuery ? mediaQuery.matches : null,
    status: contractPresent ? (root && !renderedSignal ? "environment-only" : "present") : "missing",
    notes,
  };
}

function inspectAccessiblePlayback(root: ParentNode | null | undefined): AccessiblePlaybackCapability {
  if (!root) {
    return {
      contractPresent: false,
      controlContainerPresent: false,
      seekControlPresent: false,
      seekControlNamed: false,
      namedButtonCount: 0,
      statusRegionPresent: false,
      status: "missing",
      issues: ["No rendered lesson surface was supplied for playback inspection."],
    };
  }

  const container = findPlaybackContainer(root);
  const issues: string[] = [];
  if (!container) {
    return {
      contractPresent: false,
      controlContainerPresent: false,
      seekControlPresent: false,
      seekControlNamed: false,
      namedButtonCount: 0,
      statusRegionPresent: false,
      status: "missing",
      issues: ["No playback control group with an accessible label was found."],
    };
  }

  const seek = queryWithin(container, "input[type='range']")[0] ?? null;
  const seekControlNamed = Boolean(seek && hasAccessibleName(seek, container));
  const namedButtonCount = queryWithin(container, "button").filter((button) => hasAccessibleName(button, container)).length;
  const statusRegionPresent = queryWithin(container, "[aria-live]").length > 0;

  if (!seek) issues.push("Playback has no seek range control.");
  else if (!seekControlNamed) issues.push("The seek range control has no accessible name.");
  if (namedButtonCount === 0) issues.push("Playback has no named button control.");
  if (!statusRegionPresent) issues.push("Playback has no aria-live status region for frame changes.");

  const contractPresent = Boolean(seek && seekControlNamed && namedButtonCount > 0);
  return {
    contractPresent,
    controlContainerPresent: true,
    seekControlPresent: Boolean(seek),
    seekControlNamed,
    namedButtonCount,
    statusRegionPresent,
    status: contractPresent ? (statusRegionPresent ? "present" : "environment-only") : "missing",
    issues,
  };
}

/**
 * Inspect existing registrations and a rendered lesson surface without running
 * a program, synthesising frames, or changing publication state.
 */
export function auditLessonCapabilities(requestedEngineIds: readonly string[], options: CapabilityAuditOptions = {}): CapabilityAuditReport {
  const studioIds = Object.keys(registry);
  const providedIds = options.registeredEngineIds ? options.registeredEngineIds.map(cleanId).filter(Boolean) : [];
  const knownIds = new Set([...studioIds, ...providedIds].map(canonicalId).filter((id): id is string => Boolean(id)));
  const studioIdSet = new Set(studioIds);
  const providedIdSet = new Set(providedIds.map(canonicalId).filter((id): id is string => Boolean(id)));

  const engineChecks = requestedEngineIds.map((requestedId) => {
    const requested = String(requestedId ?? "");
    const canonical = canonicalId(requested);
    const registered = Boolean(canonical && knownIds.has(canonical));
    return {
      requestedId: requested,
      canonicalId: canonical,
      registered,
      source: registered && canonical && studioIdSet.has(canonical) ? "studio-registry" : registered && canonical && providedIdSet.has(canonical) ? "provided-registry" : "none",
      ...(registered ? {} : { reason: canonical ? "No supplied lesson registry contains this engine ID." : "The requested engine ID is empty." }),
    } satisfies EngineCapability;
  });

  const registeredEngineIds = engineChecks.filter((check) => check.registered).map((check) => check.requestedId);
  const unsupportedEngineIds = engineChecks.filter((check) => !check.registered).map((check) => check.requestedId);
  const reducedMotion = inspectReducedMotion(options.root, options.matchMedia);
  const accessiblePlayback = inspectAccessiblePlayback(options.root);

  return {
    engineChecks,
    registeredEngineIds,
    unsupportedEngineIds,
    reducedMotion,
    accessiblePlayback,
    reviewReady: unsupportedEngineIds.length === 0 && reducedMotion.status === "present" && accessiblePlayback.status === "present",
    scope: {
      executionPerformed: false,
      publicationChanged: false,
      note: "Registry and DOM contract audit only; no lesson execution, grading, or publication decision was performed.",
    },
  };
}

export function CapabilityAuditPanel({ report }: { report: CapabilityAuditReport }) {
  const tone: CSSProperties = { color: report.reviewReady ? "#267b52" : "#a84455" };
  return (
    <section aria-label="Lesson capability audit" className="rounded-2xl border border-[#ead9c6] bg-[#fffaf4] p-4 text-sm text-[#252b32]">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-[#a56a3c]">BountyForge runtime audit</p>
          <h2 className="mt-1 text-base font-semibold">Lesson capability contracts</h2>
        </div>
        <strong style={tone}>{report.reviewReady ? "Review-ready contracts" : "Needs attention"}</strong>
      </header>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        <div className="rounded-xl border border-[#ead9c6] bg-white p-3"><span className="block text-xs text-[#6a5b4d]">Registered engines</span><strong>{report.registeredEngineIds.length}</strong></div>
        <div className="rounded-xl border border-[#ead9c6] bg-white p-3"><span className="block text-xs text-[#6a5b4d]">Unsupported engines</span><strong>{report.unsupportedEngineIds.length}</strong></div>
        <div className="rounded-xl border border-[#ead9c6] bg-white p-3"><span className="block text-xs text-[#6a5b4d]">Playback</span><strong>{report.accessiblePlayback.status}</strong></div>
      </div>
      <ul className="mt-4 space-y-1 text-xs" aria-label="Capability audit details">
        <li>Reduced motion: {report.reducedMotion.status}</li>
        <li>Accessible playback: {report.accessiblePlayback.status}</li>
        <li>Execution performed: no</li>
        <li>Publication changed: no</li>
      </ul>
    </section>
  );
}

export default auditLessonCapabilities;
