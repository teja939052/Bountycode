/** Match exact authored metadata before activating any optional learning workspace. */
export function matchesLearningBinding(lesson:{id?:string;version?:string;skill_id?:string},binding:{version:string;skillId:string}|undefined):boolean{
 return !!binding&&typeof lesson.version==="string"&&lesson.version.length>0&&typeof lesson.skill_id==="string"&&lesson.skill_id.length>0&&lesson.version===binding.version&&lesson.skill_id===binding.skillId;
}
