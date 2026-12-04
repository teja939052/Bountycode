import { useCallback } from 'react';
import { StudioBridge } from '@/components/learning/studio/StudioBridge';
import api from '@/services/api';

interface Props {
  language: string;
  lessonId: string;
  stepData: { title: string; content: string; widgetId: string; simulationEngineId?: string | null; simulationParameters: Record<string, unknown>; allowedActions: string[]; hints: string[]; misconceptionFeedback: Record<string, string> };
  onStepComplete: (correct: boolean) => void;
}
// Only explicit, semantically matching IDs. Generic engine IDs are not aliases.
const families = ['stack','queue','binary','insertion','bfs','percentage','two_sum_sorted','fixed_window','prefix_sum','hash_pair','next_greater','kadane','bubble','selection','merge_sort','quick_sort','heap','linked_reverse','lower_bound','variable_window','difference','recursion','subsets','lis','coin_change','intervals','gcd','bits','dfs','dijkstra','topological','dsu','bst','loop_state','c_copy','cpp_reference','python_alias','java_alias','ratio','average','profit','interest','compound','work_rate','speed','mixture','combinations','probability','data_interpretation','number_series','directions','ranking','syllogism','boolean_logic','pseudo_nested','pseudo_branch','sql_filter','sql_join','sql_group','sql_null','db_keys','os_fcfs','os_rr','os_fifo','cn_subnet','cn_latency','c_integer','cpp_overload','python_slice','java_dispatch','testing_boundary','verbal_agreement','git_ancestry'] as const;
const explicit: Record<string,string> = Object.fromEntries(families.map(f => [`studio_${f}_v1`,f]));
export function InteractiveLaboratoryPage({lessonId,stepData}:Props) {
  const transport = useCallback(async (path:string,body:Record<string,unknown>) => {
    if(path==='/api/start') return api.learningStudio.start(body as {family:string});
    if(path==='/api/action') return api.learningStudio.action(body as {session:string;action:string;value?:unknown;idempotency_key?:string});
    throw new Error('Unknown Studio command');
  },[]);
  const family=explicit[stepData.simulationEngineId??''];
  if(!family) return <section role="alert"><h2>{stepData.title}</h2><p>This lesson does not have a matching Studio capability. Use the existing verified lesson renderer.</p></section>;
  return <section><StudioBridge key={`${lessonId}:${family}`} transport={transport} initialFamily={family}/></section>;
}
export default InteractiveLaboratoryPage;
