// Public teaching replays captured by test_teja_dbms_concurrency_replay_postgres.py.
// No connection, arbitrary SQL execution, invented concurrency schedule, or hidden grading data.
import observations from './dbmsPostgresObservations.json' with {type:'json'};

const scenarios={
  pgNonrepeatableRead:'nonrepeatable',
  pgPhantomRead:'phantom',
  pgLostUpdate:'lost-update',
  pgWriteSkew:'write-skew',
  pgReadCommitted:'read-committed',
  pgSerializable:'serializable',
  pgSharedLock:'shared-lock',
  pgExclusiveLock:'exclusive-lock',
};

function replay(scenario,input){
  const modes=observations.scenarios[scenario],mode=String(input.mode??'').trim().toLowerCase();
  if(!Object.hasOwn(modes,mode))throw Error('Choose one observed schedule: '+Object.keys(modes).join(' or ')+'.');
  const {steps,result}=modes[mode];
  const source=steps.map(step=>step.sql+'; -- '+step.session).join('\n');
  const frames=steps.map((step,index)=>({
    title:step.session+' · '+step.sql.split(' ')[0],
    detail:step.detail+' Recorded PostgreSQL '+observations.postgresMajor+' outcome: '+step.observation+'.',
    source_line:index+1,
    cells:[
      {label:'Session',value:step.session,active:true},
      {label:'Observed response',value:step.observation,active:true},
      {label:'Statement',value:step.sql},
    ],
    headers:['Session','Statement','Observed response'],
    rows:steps.slice(0,index+1).map(item=>[item.session,item.sql,item.observation]),
    rowIds:steps.slice(0,index+1).map((_,i)=>'observed-'+(i+1)),
    stage:'Recorded statement '+(index+1)+' of '+steps.length,
  }));
  return {frames,result,source,observedReplay:{database:'PostgreSQL',major:observations.postgresMajor}};
}

export const dbmsPostgresModels=Object.fromEntries(
  Object.entries(scenarios).map(([engine,scenario])=>[engine,input=>replay(scenario,input)])
);
