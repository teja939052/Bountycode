import {describe,it,expect} from "vitest";
import {matchesLearningBinding} from "./learningBindingIdentity";
import {contrastAllowed} from "./contrastModel";
import {transferAllowed} from "./transferPracticeModel";
import {workspaceAllowed} from "./reasoningWorkspaceModel";
import {eliminationAllowed} from "./eliminationModel";
describe("Shared formative workspace identity gate",()=>{
 const lesson={id:"lesson",version:"1.0.0",skill_id:"coding.variables"},binding={version:"1.0.0",skillId:"coding.variables"},step={step_type:"explain",step_id:"lesson:transfer",content:"A changed case"};
 it("allows only an exact nonempty version and skill",()=>{expect(matchesLearningBinding(lesson,binding)).toBe(true);for(const mismatch of [{...lesson,version:"2.0.0"},{...lesson,skill_id:"coding.loops"},{id:"lesson"},{...lesson,version:""},{...lesson,skill_id:""}])expect(matchesLearningBinding(mismatch,binding)).toBe(false);expect(matchesLearningBinding(lesson,undefined)).toBe(false);expect(matchesLearningBinding({version:"",skill_id:""},{version:"",skillId:""})).toBe(false);});
 it("does not enable formative workspaces in assessment mode or when disabled",()=>{expect(contrastAllowed(true,"assessment",lesson,binding)).toBe(false);expect(transferAllowed(true,"assessment",lesson,step,binding)).toBe(false);expect(workspaceAllowed(true,"practice","assessment",4)).toBe(false);expect(eliminationAllowed(true,"assessment","practice",4)).toBe(false);expect(contrastAllowed(false,"learn",lesson,binding)).toBe(false);expect(transferAllowed(false,"learn",lesson,step,binding)).toBe(false);expect(workspaceAllowed(false,"practice","learn",4)).toBe(false);expect(eliminationAllowed(false,"learn","practice",4)).toBe(false);});
 it("keeps transfer activities on the authored transfer step",()=>{expect(transferAllowed(true,"learn",lesson,step,binding)).toBe(true);expect(transferAllowed(true,"learn",lesson,{...step,step_id:"lesson:example"},binding)).toBe(false);expect(transferAllowed(true,"learn",lesson,{...step,content:" "},binding)).toBe(false);});
});
