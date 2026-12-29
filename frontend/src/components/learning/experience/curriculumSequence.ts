export type CurriculumStage='foundation'|'models'|'breadth';
export type CurriculumSequence={stage:CurriculumStage;rank:number;subject_rank:number;reference_records:number;source_company_tags:number;graph_defined:boolean};
export const curriculumStageLabels:Record<CurriculumStage,string>={foundation:'Foundations',models:'Priority models',breadth:'A–Z coverage'};
