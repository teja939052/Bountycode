// Public teaching replays captured by test_teja_dbms_concurrency_replay_postgres.py.
// No connection, arbitrary SQL execution, invented concurrency schedule, or hidden grading data.
import observations from './dbmsPostgresObservations.json' with {type:'json'};
import indexPlan from './dbmsPostgresIndexPlan.json' with {type:'json'};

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

export function replayPostgresIndexPlan(){
  const source=`-- Captured PostgreSQL ${indexPlan.postgresMajor} reference fixture; fixed rows, separate from the editable model input.\n${indexPlan.query};`;
  return {
    source,
    frames:[{
      title:'Captured PostgreSQL query plan',
      detail:`EXPLAIN ANALYZE observed ${indexPlan.rowCount} result rows for this fixed fixture. PostgreSQL chose a nested loop with a bitmap index lookup; other statistics or settings may produce another plan.`,
      cells:[
        {label:'Database',value:`PostgreSQL ${indexPlan.postgresMajor}`,active:true},
        {label:'Observed result rows',value:String(indexPlan.rowCount),active:true},
        {label:'Index',value:'children_parent_id_idx'},
      ],
      headers:['Plan node','Relation or index','Estimated rows','Actual rows'],
      rows:indexPlan.nodes.map(node=>[node.type,node.index??node.relation??'—',node.estimatedRows,node.actualRows]),
      rowIds:indexPlan.nodes.map((_,i)=>`plan-${i+1}`),
      stage:'Observed EXPLAIN ANALYZE tree',
    }],
    result:indexPlan.rowCount,
    observedReplay:{database:'PostgreSQL',major:indexPlan.postgresMajor,kind:'query-plan'},
  };
}

export const dbmsPostgresModels=Object.fromEntries(
  Object.entries(scenarios).map(([engine,scenario])=>[engine,input=>replay(scenario,input)])
);
