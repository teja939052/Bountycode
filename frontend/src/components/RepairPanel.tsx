import { useEffect, useState } from "react";
import { ArrowRight, AlertTriangle, Wrench } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

type RepairMission = {
  mission_id: string;
  skill_id: string;
  title: string;
  description?: string | null;
  estimated_minutes?: number;
};

/** Read-only entry point into the canonical server-issued repair flow. */
export default function RepairPanel() {
  const navigate = useNavigate();
  const [missions, setMissions] = useState<RepairMission[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api
      .getRepairMissions()
      .then((data: { missions?: RepairMission[] }) => {
        if (alive) setMissions(data?.missions ?? []);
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
    <section className="gamification-card rounded-2xl overflow-hidden">
      <div className="flex items-center gap-2 px-5 pt-5 pb-3">
        <Wrench size={20} className="text-indigo-600" />
        <h2 className="text-base font-bold text-slate-900 uppercase tracking-wide">Repair Missions</h2>
        <span className="ml-auto rounded bg-indigo-500/15 px-2 py-0.5 font-mono text-[10px] text-indigo-600">
          {missions.length} pending
        </span>
      </div>
      <p className="px-5 pb-3 font-mono text-xs text-gray-500">
        Review the targeted lesson, then prove the repair with a fresh server-issued check.
      </p>
      {error && (
        <div role="alert" className="mx-5 mb-3 flex items-center gap-2 rounded bg-red-500/10 px-3 py-2 text-xs text-red-600">
          <AlertTriangle size={14} /> {error}
        </div>
      )}
      <div className="space-y-3 px-5 pb-5">
        {missions.map((mission) => (
          <div key={mission.mission_id} className="rounded-xl border border-slate-200 bg-slate-100 p-3">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="font-bold text-sm text-slate-900">{mission.title}</p>
                <p className="font-mono text-[10px] text-gray-500">
                  {mission.skill_id}
                  {mission.estimated_minutes ? ` · ${mission.estimated_minutes} min` : ""}
                </p>
              </div>
              <button
                type="button"
                onClick={() => navigate(`/prepare/repair/${encodeURIComponent(mission.skill_id)}`)}
                className="glass-button flex items-center gap-1 whitespace-nowrap text-xs"
              >
                Review &amp; Retest <ArrowRight size={14} />
              </button>
            </div>
            {mission.description && <p className="mt-2 text-xs text-gray-600">{mission.description}</p>}
          </div>
        ))}
      </div>
    </section>
  );
}
