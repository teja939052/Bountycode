import VisualReplay from "./VisualReplay";
import type {PracticeFrame} from "../../services/api/releasedPractice";
import {useState} from "react";
export default function SourceExampleReplay({model}:{model:unknown}){
  if (!model || typeof model!=="object" || !("version" in model) || model.version!=="source-example-v1" ||
      !("frames" in model) || !Array.isArray(model.frames) || model.frames.length<2 ||
      !("execution_verified" in model) || model.execution_verified!==false) return null;
  return <PredictionReplay key={JSON.stringify(model.frames)} frames={model.frames as PracticeFrame[]}/>;
}

function PredictionReplay({frames}:{frames:PracticeFrame[]}){
  const [prediction,setPrediction]=useState("");
  const [revealed,setRevealed]=useState(false);
  return <div className="mb-4 space-y-3">
    <form className="space-y-3 rounded-xl border border-[#d7e5dc] bg-white p-4" onSubmit={event=>{event.preventDefault();if(prediction.trim())setRevealed(true)}}>
      <label className="block text-sm font-medium">Predict before replay
        <textarea value={prediction} maxLength={2000} rows={2} required readOnly={revealed}
          onChange={event=>setPrediction(event.target.value)}
          placeholder="Describe the result you expect and the rule you used."
          className="mt-2 block w-full rounded-lg border bg-white p-3 text-sm"/>
      </label>
      {!revealed&&<button type="submit" disabled={!prediction.trim()} className="min-h-11 rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Compare with the example</button>}
    </form>
    {revealed&&<><VisualReplay frames={frames} title="Worked example replay"/>
      <p className="text-sm">Compare each step with your prediction. You can replay the explanation as often as you need.</p></>}
    <p className="mt-2 text-xs text-slate-600">Based on the authored example. This is not a runtime execution trace.</p>
  </div>;
}
