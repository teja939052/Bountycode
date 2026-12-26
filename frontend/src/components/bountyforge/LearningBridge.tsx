import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { missionApi } from "../../services/api/missions";
import { srsApi } from "../../services/api/srs";
import type { CompilerVisualTrace } from "../../services/compilerVisualization";

type LearningBridgeProps = {
  trace: CompilerVisualTrace;
  authenticated: boolean;
};

type RepairMission = {
  mission_id?: string;
  skill_id?: string;
  title?: string;
  description?: string | null;
  status?: string;
};

type RepairResponse = {
  missions?: RepairMission[];
  verified_retest_enabled?: boolean;
};

function listFrom<T>(value: unknown, key: string): T[] {
  if (Array.isArray(value)) return value as T[];
  if (value && typeof value === "object" && Array.isArray((value as Record<string, unknown>)[key])) return (value as Record<string, unknown>)[key] as T[];
  return [];
}

function missionMatchesTrace(mission: RepairMission, trace: CompilerVisualTrace): boolean {
  const searchable = `${mission.skill_id ?? ""} ${mission.title ?? ""}`.toLowerCase();
  const topics = new Set<string>([trace.language]);
  trace.causalChain.forEach((item) => item.id.split("-").forEach((token) => topics.add(token.toLowerCase())));
  trace.syntaxNodes.forEach((item) => topics.add(item.kind.toLowerCase()));
  return [...topics].some((topic) => topic.length > 2 && searchable.includes(topic))
    || /array|loop|boundary|iteration/.test(searchable) && trace.causalChain.length > 0;
}

export default function LearningBridge({ trace, authenticated }: LearningBridgeProps) {
  const [missions, setMissions] = useState<RepairMission[]>([]);
  const [dueReviews, setDueReviews] = useState<unknown[]>([]);
  const [loading, setLoading] = useState(false);
  const [available, setAvailable] = useState(false);
  const [verifiedRetestEnabled, setVerifiedRetestEnabled] = useState(false);
  const matchingMission = useMemo(() => missions.find((mission) => missionMatchesTrace(mission, trace)), [missions, trace]);

  useEffect(() => {
    if (!authenticated) {
      setMissions([]);
      setDueReviews([]);
      setAvailable(false);
      setVerifiedRetestEnabled(false);
      return;
    }
    let active = true;
    setLoading(true);
    void Promise.allSettled([missionApi.listRepairMissions(), srsApi.getDue(3)]).then(([missionResult, dueResult]) => {
      if (!active) return;
      if (missionResult.status === "fulfilled") {
        setMissions(listFrom<RepairMission>(missionResult.value, "missions"));
        setVerifiedRetestEnabled((missionResult.value as RepairResponse).verified_retest_enabled === true);
      }
      if (dueResult.status === "fulfilled") setDueReviews(listFrom<unknown>(dueResult.value, "cards"));
      setAvailable(missionResult.status === "fulfilled" || dueResult.status === "fulfilled");
      setLoading(false);
    });
    return () => { active = false; };
  }, [authenticated, trace.runId]);

  if (!authenticated || (!loading && !available)) return null;
  return (
    <section className="mt-5 border-t border-[#e3ece5] pt-4" aria-label="BountyForge learning bridge">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-[#1f7a5c]">Learning bridge · canonical state</p>
          <p className="mt-1 text-xs leading-5 text-[#526158]">Read-only links into your existing repair and spaced-retrieval systems. Visual evidence never changes mastery by itself.</p>
        </div>
        <span className="rounded-full border border-[#cbdcf2] bg-[#f5f9ff] px-2.5 py-1 text-[10px] font-black text-[#315d8f]">no write performed</span>
      </div>
      {loading ? <p className="mt-3 text-xs text-[#718077]" role="status">Checking your current repair and review queue…</p> : <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
          <p className="text-[10px] font-black uppercase tracking-[0.15em] text-[#718077]">Repair mission</p>
          {matchingMission?.mission_id && matchingMission.skill_id ? <>
            <p className="mt-2 text-sm font-black text-[#17211b]">{matchingMission.title || "Open repair mission"}</p>
            {matchingMission.description && <p className="mt-1 text-xs leading-5 text-[#526158]">{matchingMission.description}</p>}
            <Link className="mt-3 inline-block rounded-lg border border-[#1f7a5c] px-3 py-2 text-xs font-bold text-[#1f7a5c] hover:bg-[#e7f4ea]" to={`/repair/${encodeURIComponent(matchingMission.skill_id)}?mission=${encodeURIComponent(matchingMission.mission_id)}`}>Open independent retest path</Link>
            <p className="mt-2 text-[11px] leading-5 text-[#718077]">{verifiedRetestEnabled ? "The server will issue the independent retest from this repair." : "The visual lens cannot close this mission. The repair page remains the source of truth for an independent check."}</p>
          </> : <p className="mt-2 text-xs leading-5 text-[#718077]">No open repair mission matched this lens. The deterministic explanation remains advisory.</p>}
        </div>
        <div className="rounded-2xl border border-[#dbe9df] bg-[#fbfdfb] p-4">
          <p className="text-[10px] font-black uppercase tracking-[0.15em] text-[#718077]">Spaced retrieval</p>
          {dueReviews.length ? <><p className="mt-2 text-sm font-black text-[#17211b]">{dueReviews.length} review{dueReviews.length === 1 ? "" : "s"} due</p><p className="mt-1 text-xs leading-5 text-[#526158]">Keep the visual insight, then prove retention in the existing review flow.</p></> : <p className="mt-2 text-xs leading-5 text-[#718077]">No due review card was returned for this account.</p>}
          <Link className="mt-3 inline-block rounded-lg border border-[#315d8f] px-3 py-2 text-xs font-bold text-[#315d8f] hover:bg-[#f5f9ff]" to="/prepare?area=today">Open today’s canonical plan</Link>
        </div>
      </div>}
    </section>
  );
}
