/**
 * Universal Practice Renderer
 * 
 * Dynamically renders practice experiences from typed configurations.
 * Consumes ActivityIdentity and renders the appropriate component capability.
 * 
 * Session 2 owns this renderer; Session 1 owns the curriculum content.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { ActivityIdentity, ComponentCapability, PracticeConfiguration, ComponentRegistry } from "./types";
import api from "@/services/api";

// ─── Component capability registry (built incrementally by workstreams) ────
export const COMPONENT_REGISTRY: ComponentRegistry = {};

// Register a capability (called by workstream implementations)
export function registerCapability(capability: ComponentCapability) {
  COMPONENT_REGISTRY[capability.id] = capability;
}

// Get a capability by ID
export function getCapability(id: string): ComponentCapability | undefined {
  return COMPONENT_REGISTRY[id];
}

// ─── Universal Practice Renderer Component ─────────────────────────────

interface UniversalPracticeRendererProps {
  configuration: PracticeConfiguration;
  onComplete?: (result: { score: number; passed: boolean; evidence: Record<string, any> }) => void;
  onHint?: (hint: string) => void;
  onError?: (error: string) => void;
}

export function UniversalPracticeRenderer({
  configuration,
  onComplete,
  onHint,
  onError,
}: UniversalPracticeRendererProps) {
  const { activity, componentId, configuration: config, context, studentState } = configuration;
  const [capability, setCapability] = useState<ComponentCapability | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ score: number; passed: boolean; evidence: Record<string, any> } | null>(null);

  useEffect(() => {
    const cap = getCapability(componentId);
    if (cap) {
      setCapability(cap);
      setLoading(false);
    } else {
      setLoading(false);
      setError(`Component capability "${componentId}" not registered`);
    }
  }, [componentId]);

  const handleComplete = useCallback(
    (res: { score: number; passed: boolean; evidence: Record<string, any> }) => {
      setResult(res);
      onComplete?.(res);
    },
    [onComplete]
  );

  const handleHint = useCallback(
    (hint: string) => {
      onHint?.(hint);
    },
    [onHint]
  );

  const handleComponentError = useCallback(
    (err: string) => {
      setError(err);
      onError?.(err);
    },
    [onError]
  );

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-brand-primary/20 border-t-brand-primary"></div>
        <p className="mt-4 text-sm text-text-muted">Loading practice activity…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-center">
        <div className="w-10 h-10 rounded-full bg-brand-coral-pale flex items-center justify-center text-brand-coral mb-3">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3Z" />
          </svg>
        </div>
        <p className="text-sm text-text-muted">{error}</p>
      </div>
    );
  }

  if (!capability) {
    return null;
  }

  return (
    <div className="practice-workspace min-h-full">
      {/* This is where the registered component would render with its configuration */}
      {/* Component implementations are registered via registerCapability() by workstreams */}
      <div className="practice-activity-container">
        {/* Component renders here via dynamic import or registry lookup */}
        <div className="flex flex-col items-center justify-center h-full p-8 text-center">
          <div className="w-16 h-16 rounded-full bg-brand-primary/10 flex items-center justify-center text-brand-primary mb-4">
            <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <h3 className="text-lg font-bold text-text-primary mb-2">{capability.label}</h3>
          <p className="text-sm text-text-muted max-w-md">
            Practice activity: {activity.topic} ({activity.subject}) • {activity.practiceMode} mode
          </p>
          <div className="mt-6 flex gap-3">
            <button
              onClick={() => handleComplete({ score: 0, passed: false, evidence: {} })}
              className="px-4 py-2 rounded-lg border border-brand-primary/10 bg-brand-bg text-brand-muted text-sm font-medium transition-colors hover:text-text-primary"
            >
              Skip for now
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default UniversalPracticeRenderer;
