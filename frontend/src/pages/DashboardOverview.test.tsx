import {render,screen,within} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {beforeEach,describe,expect,it,vi} from "vitest";
import DashboardOverview from "./DashboardOverview";
import {requestWithRetry} from "../services/api/request";

vi.mock("../services/api/request",()=>({requestWithRetry:vi.fn()}));
vi.mock("../store/authStore",()=>({
  default:(selector:(state:unknown)=>unknown)=>selector({user:{id:"student-1",name:"Teja",plan:"free"},logout:vi.fn()}),
}));
vi.mock("../services/topicIndex",()=>({
  loadTopicLabels:()=>Promise.resolve({}),
  displayTopic:(_skill:string|undefined,title:string)=>title,
}));
vi.mock("../components/learning/experience/StudyHorizonCard",()=>({default:()=>null}));
vi.mock("../components/learning/experience/RewardHud",()=>({default:()=>null}));

const dailyPlan={revision:1,date:"2026-12-26",budget_minutes:30,accounted_minutes:5,scheduled_minutes:20,unallocated_minutes:5,over_budget_minutes:0,next_action_id:"mission-1",missions:[{id:"mission-1",title:"Arrays",domain:"dsa",kind:"lesson",content_id:"arrays",version:"v1",estimated_minutes:20,status:"planned",reason:["Build the next concept"]}],targets:[]};
const learnerState={contract_version:"student-state-v1",resume:{session_id:"session-1",lesson_id:"arrays",current_step_index:2,updated_at:"2026-12-26T08:00:00Z"},evidence:{independent:{retention_checks:5,transfer_checks:3}},misconceptions:[{misconception_id:"arrays.index",name:"Index starts at one",observations:2}],repairs:{open:1,completed:0},revisions:{due_count:2,next_due_at:"2026-12-27T08:00:00Z"},pace:{window_days:7,attempts:8,previous_window_attempts:5,trend:"up",minutes:64},readiness:{score:72,status:"developing",evidence_coverage:0.8},integrity:{server_authoritative:true}};

describe("DashboardOverview canonical learner state",()=>{
  beforeEach(()=>{
    vi.clearAllMocks();
    vi.mocked(requestWithRetry).mockImplementation((endpoint)=>{
      if(endpoint==="/api/v1/study/today")return new Promise(()=>{});
      const responses:Record<string,unknown>={
        "/api/v1/personal-dashboard/overview":learnerState,
        "/api/v1/study/preferences":{revision:0,language:"python",languages:["c","cpp","python","java"],targets:[],options:[],weekday_minutes:[30,30,30,30,30,0,0]},
        "/api/v1/study/activity-summary":{calendar:[],consistency_badges:[]},
        "/api/v1/study/evidence":{skills:[],reviews_due:2,independent_attempts:8},
      };
      return Promise.resolve(responses[endpoint]??{days:[]});
    });
  });

  it("renders server-owned learner signals without waiting for the daily plan",async()=>{
    render(<MemoryRouter><DashboardOverview/></MemoryRouter>);

    expect(await screen.findByText("Lesson in progress")).toBeInTheDocument();
    expect(screen.getByText("8 recorded attempts")).toBeInTheDocument();
    expect(screen.getByText("5 delayed checks")).toBeInTheDocument();
    expect(screen.getByText("1 recorded")).toBeInTheDocument();
    expect(screen.getByText("2 due for review")).toBeInTheDocument();
    expect(screen.getByText("72 / 100")).toBeInTheDocument();
    expect(screen.getAllByRole("link",{name:/Resume lesson/})).toHaveLength(2);
    expect(screen.getAllByRole("link",{name:/Resume lesson/})[0]).toHaveAttribute("href","/lessons/arrays");
    expect(screen.getByRole("heading",{name:"Continue where you left off."})).toBeInTheDocument();
  });

  it("makes the existing mistake notebook reachable from both navigation layouts and the revision signal",async()=>{
    render(<MemoryRouter><DashboardOverview/></MemoryRouter>);
    const desktop=within(screen.getByRole("complementary",{name:"Dashboard navigation"}));
    const mobile=screen.getByLabelText("Mobile workspace");
    expect(desktop.getByRole("link",{name:"Revision"})).toHaveAttribute("href","/mistake-notebook");
    expect(mobile.querySelector('a[href="/mistake-notebook"]')).toHaveTextContent("Revision");
    expect(await screen.findByRole("link",{name:/Review mistakes/})).toHaveAttribute("href","/mistake-notebook");
  });

  it("uses the saved lesson as the primary action while the daily plan is unavailable",async()=>{
    vi.mocked(requestWithRetry).mockImplementation((endpoint)=>{
      if(endpoint==="/api/v1/study/today")return Promise.reject(new Error("Daily plan unavailable"));
      if(endpoint==="/api/v1/personal-dashboard/overview")return Promise.resolve(learnerState);
      return Promise.resolve({days:[]});
    });
    render(<MemoryRouter><DashboardOverview/></MemoryRouter>);

    expect(await screen.findByRole("heading",{name:"Continue where you left off."})).toBeInTheDocument();
    expect(screen.getByText(/daily plan can continue loading in the background/)).toBeInTheDocument();
    expect(screen.getAllByRole("link",{name:/Resume lesson/})[0]).toHaveAttribute("href","/lessons/arrays");
    expect(screen.queryByRole("link",{name:/Open today's plan/})).not.toBeInTheDocument();
  });

  it("does not turn an unavailable projection into invented learner data",async()=>{
    vi.mocked(requestWithRetry).mockImplementation((endpoint)=>{
      if(endpoint==="/api/v1/personal-dashboard/overview")return Promise.reject(new Error("Student state unavailable"));
      if(endpoint==="/api/v1/study/today")return Promise.resolve(dailyPlan);
      if(endpoint==="/api/v1/study/preferences")return Promise.resolve({revision:0,language:"python",languages:["python"],targets:[],options:[],weekday_minutes:[30,30,30,30,30,0,0]});
      if(endpoint==="/api/v1/study/activity-summary")return Promise.resolve({calendar:[],consistency_badges:[]});
      return Promise.resolve({skills:[],reviews_due:0,independent_attempts:0});
    });
    render(<MemoryRouter><DashboardOverview/></MemoryRouter>);
    expect(await screen.findByText(/Student state unavailable/)).toBeInTheDocument();
    expect(screen.queryByText("Not enough evidence")).not.toBeInTheDocument();
  });
});
