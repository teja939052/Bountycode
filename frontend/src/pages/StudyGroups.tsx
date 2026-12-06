import { Link } from "react-router-dom";

export default function StudyGroups() {
  return <main className="max-w-xl mx-auto p-6 space-y-4"><h1 className="text-xl font-semibold">Feature availability</h1><p>Study groups are not currently available. Continue to the community.</p><Link className="btn-primary inline-block" to="/community">Continue</Link></main>;
}
