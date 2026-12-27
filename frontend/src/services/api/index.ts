import { authApi } from "./auth.ts";
import { interviewApi, bookingApi } from "./interview.ts";
import { resumeApi } from "./resume.ts";
import { billingApi } from "./billing.ts";
import { aptitudeApi } from "./aptitude.ts";
import { behavioralApi } from "./behavioral.ts";
import { hrApi } from "./hr.ts";

import { captainByteApi } from "./captainByte.ts";
import { codingApi, compilerApi } from "./coding.ts";
import { questionsApi } from "./questions.ts";
import { toolsApi } from "./tools.ts";
import { companyMocksApi, companyPrepApi } from "./companyPrep.ts";
import {companyLessonsApi} from "./companyLessons.ts";
import { gamificationApi } from "./gamification.ts";
import { enhancedApi, freePracticeApi } from "./enhanced.ts";
import { studentApi } from "./student.ts";
import { placementApi, indianPlacementApi } from "./placement.ts";
import { systemDesignApi, systemDesignTestsApi } from "./systemDesign.ts";
import { communityApi, dailyApi, learningApi } from "./community.ts";
import { adaptiveApi, predictorApi, readinessApi } from "./adaptive.ts";
import {
  personalDashboardApi,
  dsaFingerprintApi,
  playlistsApi,
  discussionsApi,
  submissionsApi,
  featuresApi,
  visualizationsApi,
  distributionsApi,
  analyticsApi,
  aiDebuggerApi,
  conceptsApi,
} from "./misc.ts";
import { learningModulesApi } from "./learningModules.ts";
import { learningStudioApi } from "./learningStudio.ts";
import { studioWorkshopApi } from "./studioWorkshop.ts";
import { scenarioApi } from "./scenario.ts";
import { curriculumApi } from "./curriculum.ts";
import { misconceptionApi } from "./misconception.ts";
import { ctDiagnosticApi } from "./ctDiagnostic.ts";
import { languagePlannerApi } from "./languagePlanner.ts";
import { studyApi } from "./study.ts";
import { freeTrialApi } from "./freeTrial.ts";
import { onboardingApi } from "./onboarding.ts";
import { adminContentApi, assignmentsApi } from "./adminContent.ts";
import { metricsApi } from "./metrics.ts";
import { flatApi } from "./flat.ts";
import { lessonsApi } from "./lessons.ts";
import lessonApi from "./lesson.ts";
import { lessonRuntimeApi } from "./lessonRuntime.ts";
import { journeyApi } from "./journey.ts";
import { flatOverrides } from "./flatOverrides.ts";
import { blogApi } from "./blog.ts";
import { experienceApi } from "./experience.ts";
import {academyApi} from "./academy.ts";
import {tracksApi} from "./tracks.ts";
import {examMemoriesApi} from "./examMemories.ts";
import { founderMissionControlApi } from "./founderMissionControl.ts";
import { generateQuestionVisualization } from "./questionVisualization.ts";
import { questionIntelligenceApi } from "./questionIntelligence.ts";
import { questionAnalyticsApi } from "./questionAnalytics.ts";

const api = {
  auth: authApi,
  interview: interviewApi,
  booking: bookingApi,
  resume: resumeApi,
  billing: billingApi,
  aptitude: aptitudeApi,
  behavioral: behavioralApi,
  hr: hrApi,
  coding: codingApi,
  compiler: compilerApi,
  captainByte: captainByteApi,
  questions: questionsApi,
  tools: toolsApi,
  companyMocks: companyMocksApi,
  companyPrep: companyPrepApi,
  companyLessons: companyLessonsApi,
  gamification: gamificationApi,
  enhanced: enhancedApi,
  freePractice: freePracticeApi,
  student: studentApi,
  placement: placementApi,
  indianPlacement: indianPlacementApi,
  systemDesign: systemDesignApi,
  systemDesignTests: systemDesignTestsApi,
  community: communityApi,
  daily: dailyApi,
  learning: learningApi,
  adaptive: adaptiveApi,
  predictor: predictorApi,
  readiness: readinessApi,
  personalDashboard: personalDashboardApi,
  dsaFingerprint: dsaFingerprintApi,
  playlists: playlistsApi,
  discussions: discussionsApi,
  submissions: submissionsApi,
  features: featuresApi,
  visualizations: visualizationsApi,
  distributions: distributionsApi,
  analytics: analyticsApi,
  aiDebugger: aiDebuggerApi,
  concepts: conceptsApi,
  learningModules: learningModulesApi,
  learningStudio: learningStudioApi,
  studioWorkshop: studioWorkshopApi,
  scenario: scenarioApi,
  curriculum: curriculumApi,
  misconception: misconceptionApi,
  ctDiagnostic: ctDiagnosticApi,
  languagePlanner: languagePlannerApi,
  study: studyApi,
  freeTrial: freeTrialApi,
  onboarding: onboardingApi,
  adminContent: adminContentApi,
  assignments: assignmentsApi,
  blog: blogApi,
  metrics: metricsApi,
  getMe: () => authApi.getMe(),
  register: (...args: Parameters<typeof authApi.register>) =>
    authApi.register.apply(authApi, args),
  login: (...args: Parameters<typeof authApi.login>) =>
    authApi.login.apply(authApi, args),
  logout: (...args: Parameters<typeof authApi.logout>) =>
    authApi.logout.apply(authApi, args),
  updateProfile: (...args: Parameters<typeof authApi.updateProfile>) =>
    authApi.updateProfile.apply(authApi, args),
  changePassword: (...args: Parameters<typeof authApi.changePassword>) =>
    authApi.changePassword.apply(authApi, args),
  forgotPassword: (...args: Parameters<typeof authApi.forgotPassword>) =>
    authApi.forgotPassword.apply(authApi, args),
  resetPassword: (...args: Parameters<typeof authApi.resetPassword>) =>
    authApi.resetPassword.apply(authApi, args),
  onboardingStatus: (...args: Parameters<typeof authApi.onboardingStatus>) =>
    authApi.onboardingStatus.apply(authApi, args),
  onboardingComplete: (
    ...args: Parameters<typeof authApi.onboardingComplete>
  ) => authApi.onboardingComplete.apply(authApi, args),
  ...flatApi,
  ...flatOverrides,
  lessons: lessonsApi,
  lesson: lessonApi,
  lessonRuntime: lessonRuntimeApi,
  journey: journeyApi,
  experience: experienceApi,
  academy: academyApi,
  tracks: tracksApi,
  examMemories: examMemoriesApi,
  founderMissionControl: founderMissionControlApi,
  questionVisualization: { generate: generateQuestionVisualization },
  questionIntelligence: questionIntelligenceApi,
  questionAnalytics: questionAnalyticsApi,
};

export default api;
export {tracksApi};
export {
  authApi,
  interviewApi,
  bookingApi,
  resumeApi,
  billingApi,
  aptitudeApi,
  behavioralApi,
  hrApi,
  codingApi,
  compilerApi,
  questionsApi,
  toolsApi,
  companyMocksApi,
  gamificationApi,
  enhancedApi,
  freePracticeApi,
  studentApi,
  placementApi,
  indianPlacementApi,
  systemDesignApi,
  systemDesignTestsApi,
  communityApi,
  dailyApi,
  learningApi,
  adaptiveApi,
  predictorApi,
  readinessApi,
  personalDashboardApi,
  dsaFingerprintApi,
  playlistsApi,
  discussionsApi,
  submissionsApi,
  featuresApi,
  visualizationsApi,
  distributionsApi,
  analyticsApi,
  aiDebuggerApi,
  conceptsApi,
  learningModulesApi,
  learningStudioApi,
  studioWorkshopApi,
  scenarioApi,
  curriculumApi,
  misconceptionApi,
  ctDiagnosticApi,
  studyApi,
  freeTrialApi,
  onboardingApi,
  blogApi,
  lessonRuntimeApi,
  founderMissionControlApi,
  generateQuestionVisualization,
  questionIntelligenceApi,
  questionAnalyticsApi,
};
