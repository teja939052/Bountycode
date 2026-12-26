import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Wrench } from "lucide-react";
import api from "../services/api";

type RepairMission = {
  mission_id: string;
  skill_id: string;
  title: string;
  description?: string | null;
  status: string;
  estimated_minutes?: number | null;
};

/**
 * Dashboard summary for the canonical repair flow.
 *
 * The verified retest is owned by /repair/:skill and the independent
 * assessment routes. Keeping this component as a summary prevents the
 * dashboard from inventing a second retest/grading endpoint.
 */
export default function RepairPanel() {
  const [missions, setMissions] = useState<RepairMission[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api
      .getRepairMissions()
      .then((data: { missions?: RepairMission[] }) => {
        if (alive) setMissions(Array.isArray(data?.missions) ? data.missions : []);
      })
      .catch(() => {
        if (alive) setError("Could not load repair missions.");
      })
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, []);

  if (loading || (!missions.length && !error)) return null;

  return (
    <section className="gamification-card rounded-2xl overflow-hidden" aria-label="Repair missions">
      <div className="flex items-center gap-2 px-5 pt-5 pb-3">
        <Wrench size={20} className="text-indigo-600" aria-hidden="true" />
        <h2 className="text-base font-bold text-slate-900 uppercase tracking-wide">Repair Missions</h2>
        {missions.length > 0 && (
          <span className="ml-auto rounded bg-indigo-500/15 px-2 py-0.5 font-mono text-[10px] text-indigo-600">
            {missions.length} pending
          </span>
        )}
      </div>

      {error ? (
        <div className="mx-5 mb-5 flex items-center gap-2 rounded bg-red-500/10 px-3 py-2 text-xs text-red-600" role="alert">
          <AlertTriangle size={14} aria-hidden="true" /> {error}
        </div>
      ) : (
        <>
          <p className="px-5 pb-3 font-mono text-xs text-gray-500">
            Review the recorded weakness, then prove the repair with an independent follow-up check.
          </p>
          <div className="space-y-3 px-5 pb-5">
            {missions.map((mission) => (
              <div
                key={mission.mission_id}
                className="rounded-xl border border-slate-200 bg-slate-100 p-3"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate font-bold text-sm text-slate-900">{mission.title}</p>
                    <p className="mt-1 font-mono text-[10px] text-gray-500">
                      {mission.skill_id} · {mission.status}
                      {mission.estimated_minutes ? ` · ${mission.estimated_minutes} min` : ""}
                    </p>
                  </div>
                  <Link
                    to={`/repair/${encodeURIComponent(mission.skill_id)}?mission=${encodeURIComponent(mission.mission_id)}`}
                    className="glass-button flex shrink-0 items-center gap-1 whitespace-nowrap text-xs"
                  >
                    Review &amp; retest <ArrowRight size={14} aria-hidden="true" />
                  </Link>
                </div>
                {mission.description && (
                  <p className="mt-2 text-xs text-gray-600">{mission.description}</p>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
