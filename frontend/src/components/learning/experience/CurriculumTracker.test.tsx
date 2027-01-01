import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {afterEach,expect,it} from "vitest";
import CurriculumTracker,{type Tracker} from "./CurriculumTracker";

afterEach(cleanup);

const tracker:Tracker={
 version:1,
 summary:{required:1,mastered:0,developing:0,learning:0,unmeasured:1,review_due:0,repair_open:0,content_gap:0,prerequisite_mapping_blocked_activities:2,skills_without_graph_definition:1},
 domains:[{domain:"c",required:1,mastered:0,developing:0,learning:0,unmeasured:1,review_due:0,repair_open:0,content_gap:0,prerequisite_mapping_blocked_activities:2,skills_without_graph_definition:1,skills:[{
  skill_id:"c.pointers.intro.02",status:"unmeasured",mastery_level:null,independent_count:0,formative_completed:false,released_activities:2,remaining_activities:2,inventory_status:"prerequisite_blocked",prerequisite_mapping_blocked_activities:2,prerequisite_graph_defined:false,prerequisites:[],unmet_prerequisites:[],review_due:false,repair_open:false,
 }]}],
};

it("shows unknown prerequisite coverage as a platform gap and includes it in the coverage filter",()=>{
 render(<MemoryRouter><CurriculumTracker tracker={tracker}/></MemoryRouter>);
 const notice=screen.getByRole("status",{name:"Curriculum coverage needs review"});
 expect(notice.textContent).toContain("2 released activities are paused");
 expect(notice.textContent).toContain("not a task for you");
 fireEvent.click(screen.getByRole("button",{name:"Coverage gaps 0"}));
 const domainButton=screen.getByText("c",{selector:"strong"}).closest("button");
 expect(domainButton).not.toBeNull();
 fireEvent.click(domainButton!);
 expect(screen.getByText(/Prerequisite coverage needs platform verification/)).toBeTruthy();
 expect(screen.getByText(/not a study task/)).toBeTruthy();
});

it("keeps the old tracker response valid and does not invent a coverage warning",()=>{
 const oldShape:Tracker={...tracker,summary:{...tracker.summary,prerequisite_mapping_blocked_activities:undefined,skills_without_graph_definition:undefined},domains:[{...tracker.domains[0],prerequisite_mapping_blocked_activities:undefined,skills_without_graph_definition:undefined,skills:[{...tracker.domains[0].skills[0],prerequisite_mapping_blocked_activities:undefined,prerequisite_graph_defined:undefined}]}]};
 render(<MemoryRouter><CurriculumTracker tracker={oldShape}/></MemoryRouter>);
 expect(screen.queryByRole("status",{name:"Curriculum coverage needs review"})).toBeNull();
});
