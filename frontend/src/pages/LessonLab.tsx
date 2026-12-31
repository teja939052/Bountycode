import { useParams } from "react-router-dom";
import PrismLessonLab from "./PrismLessonLab";
import CresnelLessonLab from "./CresnelLessonLab";
export { validCursor } from "./CresnelLessonLab";

export default function LessonLab() {
  const { slug } = useParams();
  return slug?.startsWith("prism-preview.") ? <PrismLessonLab /> : <CresnelLessonLab />;
}
