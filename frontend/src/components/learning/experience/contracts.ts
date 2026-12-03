import type {DailyPlan} from '../PreparationWorkspace';
import type {Readiness} from '../CompanyReadiness';
import type {QuestionView, Answer, Result} from '../QuestionRenderer';
import type {Frame, Action} from '../ProgramStateWidget';
import type {LabView} from '../DomainLaboratory';
import type {Guidance} from '../ContextualCoach';
export type Area='today'|'journey'|'practice'|'companies'|'assessments'|'interview'|'progress'|'profile';
export type LinkTarget={area:Area;id?:string};
export type Skill={id:string;title:string;domain:string;mastery:number|null;independent_count:number;status:'available'|'locked'|'mastered';reason:string;activity_id?:string};
export type ActivityCard={id:string;title:string;domain:string;kind:string;minutes:number;reason:string;difficulty:string;launchable?:boolean};
export type Target={id:string;company:string;role:string;deadline:string|null;readiness:Readiness;activities:ActivityCard[];blueprint_note:string};
export type LearningBlock={kind:'explain';title:string;paragraphs:string[];example?:string;checklist?:string[]}|{kind:'program';frame:Frame;instructions:string[]}|{kind:'domain';view:LabView}|{kind:'question';question:QuestionView};
export type Session={id:string;revision:number;title:string;skill:string;objective:string;reason:string;steps:{id:string;title:string;status:'done'|'current'|'upcoming'}[];current_id:string;block:LearningBlock;can_advance:boolean;completed:boolean;mode:'learning'|'repair'|'practice';coach_enabled:boolean};
export type Exam={id:string;revision:number;title:string;deadline:string;server_now:string;question:QuestionView|null;answered:number;total:number;can_finish:boolean;status:'active'|'submitted'|'expired';result?:{score:number|null;max_score:number;summary:string}};
export type Interview={id:string;revision:number;title:string;question:string|null;turn:number;status:'active'|'completed';feedback?:string;rubric?:{dimension:string;feedback:string;score:number|null}[]};
export type StudyProfile={revision:number;language:string;languages:string[];targets:{company_id:string;role_id:string;deadline:string|null}[];options:{id:string;name:string;roles:{id:string;name:string}[]}[];weekday_minutes:number[]};
export type Screen={kind:'profile';profile:StudyProfile}| {kind:'today';plan:DailyPlan}|{kind:'journey';skills:Skill[]}|{kind:'practice';activities:ActivityCard[]}|{kind:'companies';targets:Target[]}|{kind:'assessments';activities:ActivityCard[]}|{kind:'interview';activities:ActivityCard[]}|{kind:'progress';skills:Skill[];reviews_due:number|null;completed_missions:number|null;independent_attempts:number|null;as_of:string}|{kind:'session';session:Session}|{kind:'exam';exam:Exam}|{kind:'interview_session';interview:Interview};
export type Command={kind:'update_profile';revision:number;language:string;targets:StudyProfile['targets'];weekday_minutes:number[]}|{kind:'budget';minutes:number;revision:number}|{kind:'launch_mission';mission_id:string;revision:number}|{kind:'launch_activity';activity_id:string}|{kind:'launch_skill';skill_id:string;activity_id:string}|{kind:'advance';session_id:string;revision:number;step_id:string}|{kind:'lab_action';session_id:string;revision:number;step_id:string;action:Action}|{kind:'open_tool';session_id:string;revision:number;step_id:string;tool_id:string}|{kind:'finish_exam';session_id:string;revision:number}|{kind:'interview_answer';session_id:string;revision:number;answer:string}|{kind:'finish_interview';session_id:string;revision:number};
// Bind to existing authenticated APIs. These are frontend adapter methods, NOT new endpoint names.
export interface ExperiencePort {load(target:LinkTarget):Promise<Screen>; execute(command:Command,operationId:string):Promise<Screen>; submit(input:{session_id:string;revision:number;encounter_id:string;answer:Answer;operation_id:string}):Promise<{result:Result;screen:Screen}>; coach(input:{session_id:string;revision:number;step_id:string;message:string;operation_id:string}):Promise<Guidance>}
