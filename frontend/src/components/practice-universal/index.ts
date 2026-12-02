/**
 * Practice Universal - Session 2 Component Library
 * 
 * Reusable educational capabilities for the Practice and Placement Success
 * product. All components register with the Universal Practice Renderer.
 */

export { UniversalPracticeRenderer, registerCapability, getCapability, COMPONENT_REGISTRY } from "./UniversalPracticeRenderer";
export type { ActivityIdentity, ComponentCapability, PracticeConfiguration, ComponentRegistry, PracticeMode, QuestionFormat, SubjectId } from "./types";

export { codeEditorCapability, publicTestRunnerCapability, progressiveHintCapability, complexityAnalysisCapability } from "./coding-capabilities";

export { default as PracticeHub } from "./PracticeHub";
export { default as CodingWorkspace } from "./CodingWorkspace";
export { default as AssessmentWorkspace } from "./AssessmentWorkspace";
export { default as ResultsDashboard } from "./ResultsDashboard";
export { default as TodayPage } from "./TodayPage";
export { default as InterviewPreparationPage } from "./InterviewPreparationPage";
