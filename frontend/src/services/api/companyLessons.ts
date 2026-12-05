import { requestWithRetry as request } from "./request.ts";

import {lessonsApi} from "./lessons";
export const companyLessonsApi = {
  listLessons: async () => {
    const catalog=await lessonsApi.list();
    return Array.isArray(catalog?.lessons)?catalog.lessons:[];
  },
  getLesson: (slug:string)=>lessonsApi.get(slug),
  /** This compatibility surface is formative only; use authored teaching hints. */
  async getHint(slug:string,stepIndex:number,hintsUsed=0){
    const lesson=await lessonsApi.get(slug);
    const hints=lesson?.steps?.[stepIndex]?.hints;
    const hint=Array.isArray(hints)&&Number.isInteger(hintsUsed)&&hintsUsed>=0?hints[hintsUsed]:null;
    return {success:true,hint:typeof hint==="string"?hint:null,exhausted:typeof hint!=="string",awards_mastery:false};
  },
};
