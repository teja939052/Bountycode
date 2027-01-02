// Public PostgreSQL plan captured from a fixed synthetic fixture. No connection or arbitrary SQL execution.
import indexPlan from './dbmsPostgresIndexPlan.json' with {type:'json'};

export function replayPostgresIndexPlan(){
  const source=`-- Captured PostgreSQL ${indexPlan.postgresMajor} reference fixture; fixed rows, separate from the editable model input.\\n${indexPlan.query};`;
  return {
    source,
    frames:[{
      title:'Captured PostgreSQL query plan',
      detail:`EXPLAIN ANALYZE observed ${indexPlan.rowCount} result rows for this fixed synthetic reference query. PostgreSQL chose a nested loop with a bitmap index lookup; other statistics or settings may produce another plan.`,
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
