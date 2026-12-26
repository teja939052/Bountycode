import VisualReplay from "./VisualReplay";
import type {PracticeFrame} from "../../services/api/releasedPractice";
export default function SourceExampleReplay({model}:{model:unknown}){
  if (!model || typeof model!=="object" || !("version" in model) || model.version!=="source-example-v1" ||
      !("frames" in model) || !Array.isArray(model.frames) || model.frames.length<2 ||
      !("execution_verified" in model) || model.execution_verified!==false) return null;
  return <div className="mb-4"><VisualReplay frames={model.frames as PracticeFrame[]} title="Worked example replay"/>
    <p className="mt-2 text-xs text-slate-600">Based on the authored example. This is not a runtime execution trace.</p>
  </div>;
}
