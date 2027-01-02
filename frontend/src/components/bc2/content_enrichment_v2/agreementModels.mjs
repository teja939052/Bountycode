// Controlled present-tense teaching examples, not a general grammar grader.
// The annotated subject spans are generated from fixed, explicit constructions.
function oneOf(value,label,options) {
  if(!options.includes(value))throw Error(`Choose ${label}: ${options.join(', ')}.`);
  return value;
}
function trace({subject,head,modifier,number,verb,wrong,tail,why,modifierReason}) {
  const blank=`${subject} ___ ${tail}.`;
  const correct=`${subject} ${verb} ${tail}.`;
  const contrast=`${subject} ${wrong} ${tail}.`;
  return {
    frames:[
      {title:'Find the subject before choosing a verb',detail:blank,cells:[{label:'Sentence',value:blank}],
       headers:['Span','Role'],rows:[[subject,'Complete subject'],['___','Finite present-tense verb'],[tail,'Remaining predicate']],rowIds:['subject','blank','predicate'],stage:'sentence'},
      {title:'Locate the agreement controller',detail:why,cells:[{label:'Agreement controller',value:head,active:true},{label:'Grammatical number',value:number}],
       headers:['Subject span','Role','Effect on agreement'],rows:[[head,'Head / determiner construction',number],...(modifier?[[modifier,'Additional subject material',modifierReason]]:[])],rowIds:modifier?['controller','modifier']:['controller'],stage:'evidence'},
      {title:'Compare the two verb forms',detail:`For this controlled standard-English present-tense construction, the ${number} subject requires "${verb}", not "${wrong}".`,cells:[],
       headers:['Sentence','Agreement'],rows:[[correct,'Agrees with the controller'],[contrast,'Does not agree with the controller']],rowIds:['agrees','mismatch'],stage:'contrast'},
      {title:'Re-read the corrected sentence',detail:correct+' Change the grammatical controller and predict again; a nearby noun does not automatically determine the verb.',
       cells:[{label:'Sentence',value:correct},{label:'Chosen verb',value:verb,active:true}],stage:'conclusion'},
    ],
    result:verb,
  };
}
function intervening(input) {
 const head=oneOf(input.head,'head noun',['box','boxes']);
 const modifier=oneOf(input.modifier,'intervening phrase',['of tools','near a tool','of parts','near a part']);
 const number=head==='box'?'singular':'plural',verb=number==='singular'?'is':'are';
 return trace({subject:`The ${head} ${modifier}`,head,modifier,number,verb,wrong:verb==='is'?'are':'is',tail:'heavy',
   why:`The head "${head}" determines number; the noun within "${modifier}" cannot control the main verb in this sentence.`,
   modifierReason:'Not the subject head'});
}
function eachEvery(input) {
 const determiner=oneOf(input.determiner,'determiner',['Each','Every','All']);
 const noun=oneOf(input.noun,'noun',['applicant','candidate','employee']);
 const singular=determiner!=='All',number=singular?'singular':'plural';
 const nounForm=singular?noun:noun+'s';
 return trace({subject:`${determiner} ${nounForm}`,head:`${determiner} ${nounForm}`,modifier:'',number,verb:singular?'has':'have',wrong:singular?'have':'has',tail:'an ID',
  why:singular?`${determiner} with a singular count noun forms a singular subject in this construction.`:'All followed by this plural count noun forms a plural subject. This is a contrast to each/every, not a universal rule for all uses of all.'});
}
function pluralOnly(input) {
 const noun=oneOf(input.noun,'plural-only noun',['scissors','trousers']);
 const construction=oneOf(input.construction,'subject construction',['bare','one pair','two pairs']);
 const singular=construction==='one pair',number=singular?'singular':'plural';
 const head=construction==='bare'?noun:singular?'pair':'pairs';
 const modifier=construction==='bare'?'':`of ${noun}`;
 const subject=construction==='bare'?`The ${noun}`:singular?`A pair of ${noun}`:`Two pairs of ${noun}`;
 return trace({subject,head,modifier,number,verb:singular?'is':'are',wrong:singular?'are':'is',
  tail:noun==='scissors'?'sharp':'clean',
  why:construction==='bare'?`The plural-only noun "${noun}" takes plural agreement in this construction.`:
   `"${head}" is the head of the subject, so changing the number of pairs changes the verb; "${noun}" remains plural.`,
  modifierReason:'Object of of, not the subject head'});
}
export const agreementModels={interveningAgreement:intervening,eachEveryAgreement:eachEvery,pluralOnlyAgreement:pluralOnly};
