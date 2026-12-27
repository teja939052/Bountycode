// Topic-derived proposals for exact known source blobs. Never a global alias or release authority.
// Composite/ambiguous topics remain unresolved. Review each item before applying its binding.
export const PINNED_SOURCE_IDENTITIES=Object.freeze({
 "app/data/intake/questions _json_files/BountyCode_Aptitude_1000.json":"c857a4ade7abd5ae0816d63dfcdb977b7ae5e75d",
 "app/data/intake/New folder/BountyCode_QA_451_1000.json":"6ed8c8ec618e3312b121829f5a932c54edcb63ec",
 "app/data/intake/New folder/BountyCode_LR_351_1200.json":"f77cdbf35d780f7e95966929821f75199f9b4da8",
 "app/data/intake/New folder/BountyCode_VA_201_700.json":"36049cedae6946499f43eca663ff5637166703c4"
});
const groups={
 quant:{
 "aptitude.number_systems":["Number system"],"aptitude.simplification":["Simplification and approximation"],
 "aptitude.hcf_lcm":["HCF and LCM"],"aptitude.fractions_decimals":["Fractions and decimals"],
 "aptitude.percentage_fundamentals":["Percentages"],"aptitude.ratio_proportion":["Ratio and proportion","Ratio"],
 "aptitude.averages":["Averages"],"aptitude.ages":["Problems on ages"],"aptitude.profit_loss":["Profit and loss"],
 "aptitude.mixtures_alligation":["Mixtures and alligation","Mixtures"],"aptitude.time_work":["Time and work"],
 "aptitude.pipes_cisterns":["Pipes and cisterns"],"aptitude.speed_time_distance":["Time, speed and distance","Speed and distance"],
 "aptitude.trains_boats_streams":["Trains, boats and streams","Trains"],
 "aptitude.permutations_combinations":["Permutations and combinations","Permutations"],"aptitude.probability":["Probability"],
 "aptitude.mensuration":["Mensuration"],"aptitude.geometry":["Geometry"],"aptitude.data_interpretation":["Data interpretation"],
 "aptitude.algebra":["Algebra"]
 },
 logical:{
 "reasoning.series":["Number series","Letter series"],"reasoning.coding_decoding":["Coding and decoding"],
 "reasoning.direction_sense":["Directions"],"reasoning.blood_relations":["Blood relations"],
 "reasoning.ordering_ranking":["Ranking and ordering","Ranking","Ordering"],"reasoning.seating_arrangements":["Seating arrangements"],
 "reasoning.syllogisms":["Syllogisms"],"reasoning.data_sufficiency":["Data sufficiency"],
 "reasoning.clocks_calendars":["Clocks and calendars","Clocks","Calendars"],
 "reasoning.input_output":["Input-output"],"reasoning.analytical_reasoning":["Analytical reasoning"],
 "reasoning.visual_reasoning":["Spatial reasoning"],"reasoning.logical_puzzles":["Floor puzzles"]
 },
 verbal:{
 "verbal.grammar":["Subject–verb agreement","Tenses and verb forms","Articles and prepositions","Parallelism","Conditionals","Comparatives","Agreement","Prepositions","Tenses","Conjunctions","Articles","Voice","Reported speech","Modals","Verb patterns","Pronouns","Word forms","Relative clauses","Grammar and sentence completion","Quantifiers","Comparison","Inversion"],
 "verbal.vocabulary":["Vocabulary: synonyms","Vocabulary: antonyms","Vocabulary","Antonyms","Idioms","Vocabulary in context","Collocation"],
 "verbal.reading_comprehension":["Reading comprehension"],"verbal.para_jumbles":["Sentence ordering","Para jumbles"],
 "verbal.business_communication":["Business English"]
 }
};
const section={quantitative_aptitude:"quant",quant:"quant",logical_reasoning:"logical",logical:"logical",verbal_ability:"verbal",verbal:"verbal"};
export function proposedSkill(row, fallback){
 const domain=section[row.section]??section[fallback];
 if(!domain||typeof row.topic!=="string")return null;
 const matches=Object.entries(groups[domain]).filter(([,topics])=>topics.includes(row.topic));
 return matches.length===1?matches[0][0]:null;
}
export function propose(inputs,validSkill,choiceStatus){
 const proposals=[],unresolved=[],seen=new Set();
 for(const input of inputs){
  if(!Object.hasOwn(PINNED_SOURCE_IDENTITIES,input.path)||PINNED_SOURCE_IDENTITIES[input.path]!==input.sha)throw Error("Unreviewed source identity: "+input.path);
  if(!Array.isArray(input.rows))throw Error("Expected rows");
  for(const row of input.rows){
   if(typeof row.id!=="string"||!row.id.trim()||seen.has(row.id))throw Error("Invalid or duplicate identity");
   seen.add(row.id);
   const skill=proposedSkill(row,input.domain);
   const reason=choiceStatus(row)!=="consistent_key"?"answer_key_review":!skill?"topic_requires_item_review":!validSkill(skill)?"unknown_canonical_skill":null;
   const identity={id:row.id,source_path:input.path,source_blob:input.sha};
   if(reason)unresolved.push({...identity,reason});
   else proposals.push({...identity,proposed_skill_id:skill,review_state:"UNVERIFIED",publication_authorized:false});
  }
 }
 return {schema:1,scope:"topic mapping proposals only; no canonical binding or release approval",proposals,unresolved};
}
