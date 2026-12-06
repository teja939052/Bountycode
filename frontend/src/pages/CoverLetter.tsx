import { Link } from "react-router-dom";

export default function CoverLetter() {
  return <main className="max-w-xl mx-auto p-6 space-y-4"><h1 className="text-xl font-semibold">Feature availability</h1><p>Cover-letter generation is not currently available. Continue with resume preparation.</p><Link className="btn-primary inline-block" to="/resume">Continue</Link></main>;
}
