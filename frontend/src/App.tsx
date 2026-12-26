import {
  BrowserRouter as Router,
  Routes,
  Route,
  useLocation,
  useNavigate,
  useParams,
  Navigate,
} from "react-router-dom";
import {
  useEffect,
  Suspense,
  useState,
  useCallback,
  useRef,
  lazy,
} from "react";
import useAuthStore from "./store/authStore";
const Navbar=lazy(()=>import("./components/Navbar"));
const Footer=lazy(()=>import("./components/Footer"));
import ErrorBoundary from "./components/ErrorBoundary";
import RouteErrorBoundary from "./components/RouteErrorBoundary";
import FeatureErrorBoundary from "./components/FeatureErrorBoundary";
import ProtectedRoute from "./components/ProtectedRoute";
import AdminGuard from "./components/AdminGuard";
import SupabaseAuthCallback from "./pages/SupabaseAuthCallback";
const LinkLegacyAccount=lazy(()=>import("./pages/LinkLegacyAccount"));
const SecurityMFA=lazy(()=>import("./pages/SecurityMFA"));
import { isSupabaseAuth, isSupabaseGoogle, hasSupabaseSession, getSupabaseAccessToken } from "./services/auth/supabaseClient";
import { API_BASE } from "./services/api/request";
import { browserCompilerEnabled, compilerWarmupLanguages, prepareBrowserRuntime } from "./services/browserCompiler";
import OnboardingGuard from "./components/OnboardingGuard";
const CustomCursor=lazy(()=>import("./components/CustomCursor"));
import { DashboardSkeleton } from "./components/ui/Skeleton";
import { ToastProvider } from "./components/Toast";
import { ThemeProvider } from "./components/ThemeProvider";
import { JuiceProvider, useJuice } from "./juice/JuiceProvider";
import CookieBanner from "./components/CookieBanner";
const LaunchLanding=lazy(()=>import("./pages/LaunchLanding"));
const LaunchAuth=lazy(()=>import("./pages/LaunchAuth"));
const loadDashboard=()=>import("./pages/DashboardOverview");
const LaunchDashboard = lazy(loadDashboard);
const PreviewOnboarding = lazy(() => import("./pages/LaunchDashboard").then(m => ({ default: m.PreviewOnboarding })));

const loadAuthLayout=()=>import("./components/AuthLayout");
const AuthLayout = lazy(loadAuthLayout);
const Onboarding = lazy(() => import("./components/Onboarding"));
const XPPopup = lazy(() => import("./components/XPPopup"));
const CelebrationOverlay = lazy(
  () => import("./components/CelebrationOverlay"),
);
const BottomNav = lazy(() => import("./components/BottomNav"));

const ReleasedPracticePage = lazy(() => import("./pages/ReleasedPracticePage"));
const ReferenceMissionPage = lazy(() => import("./pages/ReferenceMissionPage"));
const IndependentAssessmentPage = lazy(() => import("./pages/IndependentAssessmentPage"));
const loadStudentExperience=()=>import("@/components/learning/experience/StudentExperience");
const StudentExperience = lazy(() => loadStudentExperience().then(m => ({ default: m.StudentExperience })));
export function preloadInitialRoute(){
  const path=window.location.pathname;
  if(path==="/dashboard"||path==="/prepare"){
    void loadAuthLayout().catch(()=>{});
    void (path==="/dashboard"?loadDashboard():loadStudentExperience()).catch(()=>{});
  }
}
import { experienceApi } from "@/services/api/experience";
import type { Area } from "@/components/learning/experience/contracts";

import {

  OnboardingFlow,
  Dashboard,
  Interview,
  InterviewSession,
  InterviewBooking,
  InterviewReplay,
  ResumeBuilder,
  ResumeStudio,
  ATSOptimizer,
  Pricing,
  PlacementCalendar,
  NotFound,
  CodePlayground,
  CompareVisualizer,
  AptitudeTest,
  CoverLetter,
  SystemDesign,
  CodingChallenge,
  Settings,
  History,
  DailyDrill,
  StudyGroups,
  Predictor,
  QuestionBank,
  PracticeMode,
  MyProgress,
  AlumniExperiences,
  PlacementDrives,
  CareerProfile,
  ApplicationTracker,
  Analytics,
  Enterprise,
  PublicCompiler,
  SolveProblem,
  ForgotPassword,
  ResetPassword,
  IndianPlacement,
  TowerDashboard,
  StudyTimer,
  CTDiagnosticPage,
  StudyGoals,
  ProblemOfTheDay,
  DSAVisualizer,
  ResumeATS,
  MockOA,
  LearningHub,
  LanguageJourney,
  LessonView,
  LessonPlayer,
  Lessons,
  StudyLibrary,
  AdminDashboard,
  Topics,
  TopicProblems,
  PersonalDashboard,
  StudentDashboard,
    AdaptivePath,
    LearningModules,
    CurriculumHub,
    LearnTrack,
    Profile,
    LearnLesson,
    ContentBundles,
    FreeTrial,
   PwaSetup,
   AdminContent,
   MyAssignments,
   AIMentor,
   Home,
   Prepare,
   Practice,
   Career,
   Community,
   Concepts,
   SQLPracticeStudio,
   MistakeNotebook,
   Terms,
   Privacy,
   Blogs,
   ArticlePage,
   PercentagesAcademy,
   CodingAcademy,
   TargetPage,
   LoopsVertical,
   GamificationDashboard,
   SkillMap,
   RepairMission,
   ReadinessPage,
   TwoPointersMission,
   SubjectOverview,
   ModuleOverview,
   ConceptWorkspace,
   CodeWorkspace,
   SQLWorkspace,
   DebugChallengePage,
   ComponentGallery,
 } from "./pages/lazy";

function AnimatedRoutes() {
  const location = useLocation();
  const navigate = useNavigate();
  const params = new URLSearchParams(location.search);
  const areas: readonly Area[] = ["today", "journey", "practice", "companies", "assessments", "interview", "progress", "profile"];
  const requestedArea = params.get("area") as Area | null;
  const prepareArea: Area = requestedArea && areas.includes(requestedArea) ? requestedArea : "today";
  const prepareId = params.get("id") || undefined;
  const lastTrackedPath = useRef<string | null>(null);

  // Track page views for analytics (throttled: once per path, StrictMode-safe)
  useEffect(() => {
    if (window.localStorage.getItem("cookie_consent") !== "accepted") return;
    if (lastTrackedPath.current === location.pathname) return;
    lastTrackedPath.current = location.pathname;

    if (window.gtag) {
      window.gtag("event", "page_view", { page_path: location.pathname });
    }
    // Send only the normalized route; no search parameters, emails or user IDs.
    // In Supabase mode the verified bearer allows owner analytics to count
    // registered activity, without trusting a client-provided user_id.
    const track = async () => {
      const token = (isSupabaseAuth || hasSupabaseSession()) ? await getSupabaseAccessToken().catch(() => null) : null;
      await fetch(`${API_BASE}/api/v1/analytics/track`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ event: "page_view", path: location.pathname, analytics_consent: "granted" }),
      }).catch(() => {});
    };
    const timer=window.setTimeout(()=>{void track()},1500);
    return ()=>{window.clearTimeout(timer);lastTrackedPath.current=null};
  }, [location.pathname]);

  return (
    <Routes location={location}>
      <Route path="/" element={<LaunchLanding />} />
      <Route path="/demo/journey" element={<Navigate to="/prepare?area=journey" replace />} />
      <Route path="/login" element={<LaunchAuth key="login" mode="login" />} />
      <Route path="/register" element={<LaunchAuth key="register" mode="register" />} />
      <Route path="/auth/callback" element={<SupabaseAuthCallback />} />
      <Route path="/auth/link-account" element={<LinkLegacyAccount />} />
       <Route path="/security/mfa" element={<ProtectedRoute><SecurityMFA /></ProtectedRoute>} />
      <Route path="/compiler" element={<PublicCompiler />} />
      <Route path="/compiler/:language" element={<PublicCompiler />} />
      <Route path="/compiler/:language/examples" element={<PublicCompiler />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
<Route path="/pricing" element={<Pricing />} />
<Route path="/free-trial" element={<FreeTrial />} />
<Route path="/terms" element={<Terms />} />
<Route path="/privacy" element={<Privacy />} />
<Route path="/blogs" element={<Blogs />} />
<Route path="/blog/:slug" element={<ArticlePage />} />
<Route path="/percentages-academy" element={<PercentagesAcademy />} />
<Route path="/coding-academy" element={<CodingAcademy />} />
<Route path="/target" element={<TargetPage />} />
<Route path="/loops" element={<LoopsVertical />} />

<Route path="/content" element={<ContentBundles />} />
      <Route
        path="/onboarding"
        element={
          <ProtectedRoute>
            <PreviewOnboarding />
          </ProtectedRoute>
        }
      />

      {/* Admin access should not be blocked by a student's onboarding gate. */}
      <Route path="/admin" element={
        <ProtectedRoute>
          <AdminGuard><AdminDashboard /></AdminGuard>
        </ProtectedRoute>
      } />

      <Route
        element={
          <ProtectedRoute>
            <OnboardingGuard>
              <AuthLayout />
            </OnboardingGuard>
          </ProtectedRoute>
        }
      >
        <Route path="/dashboard" element={<LaunchDashboard />} />
        <Route path="/gamification" element={<GamificationDashboard />} />
        <Route
          path="/student-dashboard"
          element={<Navigate to="/dashboard" replace />}
        />
        <Route
          path="/my-dashboard"
          element={<Navigate to="/dashboard" replace />}
        />
        <Route path="/home" element={<Home />} />
        <Route path="/hub" element={<Home />} />

        <Route path="/practice" element={<Practice />} />
        <Route path="/sql-practice" element={<SQLPracticeStudio />} />
        <Route path="/mistake-notebook" element={<MistakeNotebook />} />
        <Route path="/ct-diagnostic" element={<CTDiagnosticPage />} />
        <Route path="/career" element={<Career />} />
        <Route path="/lessons" element={<Lessons />} />
        <Route path="/prepare/practice/:questionId" element={<ReleasedPracticePage />} />
        <Route path="/prepare/reference/:itemId" element={<ReferenceMissionPage />} />
        <Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage />} />
        <Route path="/lessons/:lessonId" element={<LessonPlayer />} />
        <Route path="/skills" element={<SkillMap />} />
        <Route
          path="/repair/:skillId"
          element={
            <FeatureErrorBoundary featureName="Repair">
              <RepairMission />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/two-pointers"
          element={
            <FeatureErrorBoundary featureName="TwoPointers">
              <TwoPointersMission />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/subjects/:subjectKey"
          element={
            <FeatureErrorBoundary featureName="SubjectOverview">
              <SubjectOverviewRoute />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/module/:skillId"
          element={
            <FeatureErrorBoundary featureName="ModuleOverview">
              <ModuleOverviewRoute />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/lesson/:lessonId"
          element={
            <FeatureErrorBoundary featureName="ConceptWorkspace">
              <ConceptWorkspaceRoute />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/code-workspace"
          element={
            <FeatureErrorBoundary featureName="CodeWorkspace">
              <CodeWorkspace />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/sql-workspace"
          element={
            <FeatureErrorBoundary featureName="SQLWorkspace">
              <SQLWorkspace />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/debug-challenge"
          element={
            <FeatureErrorBoundary featureName="DebugChallengePage">
              <DebugChallengePage />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/gallery"
          element={
            <FeatureErrorBoundary featureName="ComponentGallery">
              <ComponentGallery />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/readiness"
          element={
            <FeatureErrorBoundary featureName="Readiness">
              <ReadinessPage />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/analytics"
          element={<Navigate to="/dashboard" replace />}
        />
        <Route path="/learning" element={<Navigate to="/learn" replace />} />
        <Route path="/concepts" element={<Concepts />} />

        {/* Interview Routes */}
        <Route
          path="/interview"
          element={
            <FeatureErrorBoundary featureName="Interview">
              <Interview />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/interview/:interviewId"
          element={
            <FeatureErrorBoundary featureName="Interview">
              <InterviewSession />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/interview-booking"
          element={
            <FeatureErrorBoundary featureName="Interview">
              <InterviewBooking />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/interview-replay/:interviewId"
          element={
            <FeatureErrorBoundary featureName="Interview">
              <InterviewReplay />
            </FeatureErrorBoundary>
          }
        />

        {/* Career Routes */}
        <Route
          path="/resume"
          element={
            <FeatureErrorBoundary featureName="Resume">
              <ResumeBuilder />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/resume-studio"
          element={
            <FeatureErrorBoundary featureName="Resume">
              <ResumeStudio />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/ats"
          element={
            <FeatureErrorBoundary featureName="Resume">
              <ATSOptimizer />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/cover-letter"
          element={
            <FeatureErrorBoundary featureName="Career">
              <CoverLetter />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/career-profile"
          element={
            <FeatureErrorBoundary featureName="Career">
              <CareerProfile />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/applications"
          element={
            <FeatureErrorBoundary featureName="Career">
              <ApplicationTracker />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/resume-ats"
          element={
            <FeatureErrorBoundary featureName="Resume">
              <ResumeATS />
            </FeatureErrorBoundary>
          }
        />

        {/* Assessment Routes */}
        <Route
          path="/aptitude"
          element={
            <FeatureErrorBoundary featureName="Assessment">
              <AptitudeTest />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/mock-oa"
          element={
            <FeatureErrorBoundary featureName="Assessment">
              <MockOA />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/coding"
          element={
            <FeatureErrorBoundary featureName="Assessment">
              <CodingChallenge />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/daily-drill"
          element={
            <FeatureErrorBoundary featureName="Assessment">
              <DailyDrill />
            </FeatureErrorBoundary>
          }
        />
        {/* System Design & Company Prep */}
        <Route
          path="/system-design"
          element={
            <FeatureErrorBoundary featureName="System Design">
              <SystemDesign />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/predictor"
          element={
            <FeatureErrorBoundary featureName="Assessment">
              <Predictor />
            </FeatureErrorBoundary>
          }
        />

        <Route path="/settings" element={<Settings />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/history" element={<History />} />

        {/* Question Bank Routes */}
        <Route
          path="/question-bank"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <QuestionBank />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/question-bank/progress"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <MyProgress />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/question-bank/:questionId"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <PracticeMode />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/problem-of-the-day"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <ProblemOfTheDay />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/problems"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <Topics />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/problems/:topic"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <TopicProblems />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/solve/:id"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <SolveProblem />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/playground"
          element={
            <FeatureErrorBoundary featureName="Compiler">
              <CodePlayground />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/dsa-visualizer"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <DSAVisualizer />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/visualize/compare"
          element={
            <FeatureErrorBoundary featureName="Question Bank">
              <CompareVisualizer />
            </FeatureErrorBoundary>
          }
        />

        {/* Gamification Routes */}
        <Route
          path="/tower"
          element={
            <FeatureErrorBoundary featureName="Gamification">
              <TowerDashboard />
            </FeatureErrorBoundary>
          }
        />

        {/* Learning Routes */}
        <Route path="/learn" element={<Navigate to="/learn/python" replace />} />
        <Route
          path="/learn/:languageId"
          element={
            <FeatureErrorBoundary featureName="Learning">
              <LearningHub />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/learn/modules"
          element={<Navigate to="/learn" replace />}
        />
        <Route
          path="/learn/:languageId/:levelId/:lessonId"
          element={
            <FeatureErrorBoundary featureName="Learning">
              <LessonView />
            </FeatureErrorBoundary>
          }
        />
         <Route
          path="/modules"
          element={
            <FeatureErrorBoundary featureName="Learning">
              <LearningModules />
            </FeatureErrorBoundary>
          }
        />
        <Route path="/adaptive" element={<Navigate to="/learn" replace />} />
        <Route path="/languages" element={<Navigate to="/learn" replace />} />
        <Route
          path="/languages/:languageId"
          element={<Navigate to="/learn" replace />}
        />
        <Route path="/curriculum" element={<Navigate to="/learn" replace />} />
        <Route
          path="/curriculum/:trackId"
          element={<Navigate to="/learn" replace />}
        />
        <Route
          path="/curriculum/:trackId/:lessonId"
          element={<Navigate to="/learn" replace />}
        />
        {/* Unified student experience (A-Z + Experience V1) */}
        <Route
          path="/prepare"
          element={
            <ProtectedRoute>
              <StudentExperience
                target={{ area: prepareArea, id: prepareId }}
                port={experienceApi}
                navigate={(t) => {
                  const next = new URLSearchParams({ area: t.area });
                  if (t.id) next.set("id", t.id);
                  navigate(t.area === "today" && !t.id ? "/dashboard" : "/prepare?" + next.toString());
                }}
              />
            </ProtectedRoute>
          }
        />
        <Route path="/study" element={<Navigate to="/learn" replace />} />

        {/* Study Tools */}
        <Route
          path="/study-timer"
          element={
            <FeatureErrorBoundary featureName="Study Tools">
              <StudyTimer />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/study-goals"
          element={
            <FeatureErrorBoundary featureName="Study Tools">
              <StudyGoals />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/ai-mentor"
          element={
            <FeatureErrorBoundary featureName="Study Tools">
              <AIMentor />
            </FeatureErrorBoundary>
          }
        />

        {/* Indian Placement Prep */}
        <Route
          path="/indian-placement"
          element={
            <FeatureErrorBoundary featureName="Placement">
              <IndianPlacement />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/alumni-experiences"
          element={
            <FeatureErrorBoundary featureName="Placement">
              <AlumniExperiences />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/placement-drives"
          element={
            <FeatureErrorBoundary featureName="Placement">
              <PlacementDrives />
            </FeatureErrorBoundary>
          }
        />
        <Route
          path="/placement-calendar"
          element={
            <FeatureErrorBoundary featureName="Placement">
              <PlacementCalendar />
            </FeatureErrorBoundary>
          }
        />

        {/* Community Routes */}
        <Route
          path="/community"
          element={
            <FeatureErrorBoundary featureName="Community">
              <Community />
            </FeatureErrorBoundary>
          }
        />

        {/* PWA */}
        <Route
          path="/pwa"
          element={
            <ProtectedRoute>
              <PwaSetup />
            </ProtectedRoute>
          }
        />

        {/* Admin */}

        <Route
          path="/admin-content"
          element={<Navigate to="/admin" replace />}
        />
        <Route
          path="/my-assignments"
          element={<Navigate to="/dashboard" replace />}
        />

        {/* Gamification Hub Redirects */}

        {/* Removed-page redirects (August 2026 cleanup) — keep old links alive */}
        <Route path="/academy" element={<Navigate to="/prepare?area=journey" replace />} />
        <Route path="/journey" element={<Navigate to="/prepare?area=journey" replace />} />
        <Route path="/company-prep" element={<Navigate to="/prepare?area=companies" replace />} />
        <Route path="/quiz" element={<Navigate to="/question-bank" replace />} />
        <Route path="/levels" element={<Navigate to="/tower" replace />} />
        <Route path="/onboarding/diagnostic" element={<Navigate to="/onboarding" replace />} />
        <Route path="/mass-recruiter" element={<Navigate to="/question-bank" replace />} />
        <Route path="/admin/content-corpus" element={<Navigate to="/admin-content" replace />} />
        <Route path="/admin/exam-review" element={<Navigate to="/admin-content" replace />} />

        {/* Six primary navigation hubs (canonical destinations) */}
        <Route path="/company-tracks" element={<Navigate to="/prepare?area=companies" replace />} />

        {/* Parameterized removed-page redirects */}
        <Route path="/tracks/:param" element={<Navigate to="/company-tracks" replace />} />
        <Route path="/question/:param" element={<LegacyQuestionRoute />} />
        <Route path="/modules/:param" element={<Navigate to="/learn/modules" replace />} />
        <Route path="/pattern/:param" element={<Navigate to="/problems" replace />} />
        <Route path="/worlds/:param" element={<Navigate to="/company-tracks" replace />} />
        <Route path="/mission/sliding-window" element={<Navigate to="/question-bank" replace />} />
        <Route path="/mission/sliding-window/result" element={<Navigate to="/question-bank" replace />} />
        <Route path="/lesson/variables-state" element={<Navigate to="/learn/python" replace />} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

function PageSuspense({ children }) {
  return <Suspense fallback={<DashboardSkeleton />}>{children}</Suspense>;
}

function CompilerWarmupOnEntry() {
  const location = useLocation();
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const controllers: AbortController[] = [];
    const languages = compilerWarmupLanguages(location.pathname).filter(browserCompilerEnabled);
    const start = () => {
      languages.forEach(language => {
        const controller = new AbortController();
        controllers.push(controller);
        void prepareBrowserRuntime(language, controller.signal).catch(() => {});
      });
    };
    const idleWindow = window as Window & {
      requestIdleCallback?: (callback: () => void, options?: { timeout: number }) => number;
      cancelIdleCallback?: (handle: number) => void;
    };
    let idle: number;
    let usedIdleCallback = false;
    if (typeof idleWindow.requestIdleCallback === "function") {
      idle = idleWindow.requestIdleCallback(start, { timeout: 700 });
      usedIdleCallback = true;
    } else idle = window.setTimeout(start, 300);
    return () => {
      if (usedIdleCallback && typeof idleWindow.cancelIdleCallback === "function") idleWindow.cancelIdleCallback(idle);
      else window.clearTimeout(idle as number);
      controllers.forEach(controller => controller.abort());
    };
  }, [location.pathname]);
  return null;
}

function AppContent() {
  const launchLocation = useLocation();
  const signedIn = useAuthStore(s => Boolean(s.user));
  const focusedLaunch = signedIn || ["/", "/login", "/register", "/onboarding", "/demo/journey", "/dashboard"].includes(launchLocation.pathname) || launchLocation.pathname.startsWith("/prepare") || launchLocation.pathname === "/compiler" || launchLocation.pathname.startsWith("/compiler/");
  const { showXP, showLevelUp, showStreakCeremony, showBadgeUnlock, play } =
    useJuice();
  const [xpPopup, setXpPopup] = useState({
    show: false,
    xp: 0,
    level: 0,
    streak: 0,
    badges: [],
  });
  const [celebration, setCelebration] = useState({
    show: false,
    type: "confetti",
    title: "",
    subtitle: "",
    xp: 0,
  });
  const [searchOpen, setSearchOpen] = useState(false);
  const searchInputRef = useRef(null);

  // Global XP listener — components can dispatch "xp-gained" event
  useEffect(() => {
    const handler = (e) => {
      const { xp, level, streak, badges } = e.detail || {};
      if (xp) {
        setXpPopup({
          show: true,
          xp,
          level: level || 0,
          streak: streak || 0,
          badges: badges || [],
        });
        showXP(xp, window.innerWidth / 2, window.innerHeight / 2);
        if (level) {
          setTimeout(() => showLevelUp(level), 300);
        }
        if (streak && (streak % 7 === 0 || streak === 1)) {
          setTimeout(() => showStreakCeremony(streak), 500);
        }
        if (badges && badges.length > 0) {
          badges.forEach((badge, i) => {
            setTimeout(() => showBadgeUnlock(badge), i * 800 + 500);
          });
        }
      }
    };
    const celebrationHandler = (e) => {
      const { type, title, subtitle, xp, message } = e.detail || {};
      setCelebration({
        show: true,
        type: type || "confetti",
        title: title || message || "",
        subtitle: subtitle || "",
        xp: xp || 0,
      });
      if (type === "levelup") {
        showLevelUp(title ? parseInt(title) : 1);
      }
      if (type === "streak") {
        showStreakCeremony(parseInt(subtitle) || 1);
      }
      if (type === "badge") {
        showBadgeUnlock({ name: title, emoji: "🏅" });
      }
      if (xp) {
        showXP(xp, window.innerWidth / 2, window.innerHeight / 2);
      }
    };
    window.addEventListener("xp-gained", handler);
    window.addEventListener("celebrate", celebrationHandler);
    return () => {
      window.removeEventListener("xp-gained", handler);
      window.removeEventListener("celebrate", celebrationHandler);
    };
  }, [showXP, showLevelUp, showStreakCeremony, showBadgeUnlock]);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeydown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
      if (e.key === "Escape" && searchOpen) {
        setSearchOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeydown);
    return () => window.removeEventListener("keydown", handleKeydown);
  }, [searchOpen]);

  return (
    <>
      <CompilerWarmupOnEntry />
      <div className="min-h-screen flex flex-col relative">
        {!focusedLaunch && <Suspense fallback={null}><CustomCursor /></Suspense>}
        <div className="relative z-10 flex flex-col min-h-screen">
          {!focusedLaunch && <Suspense fallback={null}><Navbar /></Suspense>}
          <main className="flex-1" id="main-content" role="main">
            <PageSuspense>
              <RouteErrorBoundary>
                <AnimatedRoutes />
              </RouteErrorBoundary>
            </PageSuspense>
          </main>
          {!focusedLaunch && <Suspense fallback={null}><Footer /></Suspense>}
          <CookieBanner />
          <Suspense fallback={null}>
            {!focusedLaunch && <Onboarding />}
            {xpPopup.show && <XPPopup
              show={xpPopup.show}
              xpGained={xpPopup.xp}
              level={xpPopup.level}
              streak={xpPopup.streak}
              newBadges={xpPopup.badges}
              onClose={() => setXpPopup((prev) => ({ ...prev, show: false }))}
            />}
            {celebration.show && <CelebrationOverlay
              show={celebration.show}
              type={celebration.type}
              title={celebration.title}
              subtitle={celebration.subtitle}
              diamonds={celebration.xp}
              onClose={() =>
                setCelebration((prev) => ({ ...prev, show: false }))
              }
            />}
          </Suspense>
          <Suspense fallback={null}>
            {!focusedLaunch && <BottomNav />}
          </Suspense>
        </div>
        {!focusedLaunch && <div className="h-16 md:hidden" />}
      </div>
    </>
  );
}

export default function App() {
  const { loadUser } = useAuthStore();

  useEffect(() => {
    // The callback must process OAuth/recovery tokens before app hydration.
    if (window.location.pathname !== "/auth/callback") void loadUser();
    if (!isSupabaseGoogle) return;
    const handleSession = (event:Event) => {
      if (window.location.pathname === "/auth/callback") return;
      const detail=(event as CustomEvent).detail;
      if(detail?.identityChanged)useAuthStore.getState().invalidateSession();
      if(detail?.signedOut){useAuthStore.setState({user:null,loading:false});return;}
      void loadUser();
    };
    window.addEventListener("bounty-auth-session", handleSession);
    return () => window.removeEventListener("bounty-auth-session", handleSession);
  }, [loadUser]);

  return (
    <ErrorBoundary>
      <ToastProvider>
        <ThemeProvider>
          <JuiceProvider>
            <Router>
              <AppContent />
            </Router>
          </JuiceProvider>
        </ThemeProvider>
      </ToastProvider>
    </ErrorBoundary>
  );
}

function SubjectOverviewRoute(){const {subjectKey}=useParams();return subjectKey?<SubjectOverview subjectKey={subjectKey}/>:<Navigate to="/learn" replace/>;}
function ModuleOverviewRoute(){const {skillId}=useParams();return skillId?<ModuleOverview skillId={skillId}/>:<Navigate to="/learn" replace/>;}
function ConceptWorkspaceRoute(){const {lessonId}=useParams();return lessonId?<ConceptWorkspace lessonId={lessonId}/>:<Navigate to="/learn" replace/>;}

function LegacyQuestionRoute(){const {param}=useParams();return <Navigate to={param?"/question-bank/"+encodeURIComponent(param):"/question-bank"} replace/>;}
