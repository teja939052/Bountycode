import { useCallback } from "react";
import { StudioBridge } from "@/components/learning/studio/StudioBridge";
import api from "@/services/api";

interface Props {
  language: string;
  lessonId: string;
  stepData: { title: string; content: string; widgetId: string; simulationEngineId?: string | null; simulationParameters: Record<string, unknown>; allowedActions: string[]; hints: string[]; misconceptionFeedback: Record<string, string> };
  onStepComplete: (correct: boolean) => void;
}
// Only explicit, semantically matching IDs. Generic engine IDs are not aliases.
const families = ['stack','queue','binary','insertion','bfs','percentage','two_sum_sorted','fixed_window','prefix_sum','hash_pair','next_greater','kadane','bubble','selection','merge_sort','quick_sort','heap','linked_reverse','lower_bound','variable_window','difference','recursion','subsets','lis','coin_change','intervals','gcd','bits','dfs','dijkstra','topological','dsu','bst','loop_state','c_copy','cpp_reference','python_alias','java_alias','ratio','average','profit','interest','compound','work_rate','speed','mixture','combinations','probability','data_interpretation','number_series','directions','ranking','syllogism','boolean_logic','pseudo_nested','pseudo_branch','sql_filter','sql_join','sql_group','sql_null','db_keys','os_fcfs','os_rr','os_fifo','cn_subnet','cn_latency','c_integer','cpp_overload','python_slice','java_dispatch','testing_boundary','verbal_agreement','git_ancestry','apt_hcf','apt_lcm','apt_remainder','apt_divisibility','apt_fraction','apt_discount','apt_reverse_percent','apt_age','apt_train','apt_boat','apt_pipes','apt_partnership','apt_permutation','apt_dice','apt_rectangle','apt_cuboid','apt_surface','apt_triangle','apt_linear','apt_ap_sum','reason_geometric','reason_clock','reason_calendar','reason_code_shift','reason_seating','reason_set_union','reason_manhattan','ct_demorgan','ct_short_circuit','pseudo_bounds','pseudo_break','pseudo_continue','pseudo_return','dsa_inversions','dsa_distinct','dsa_frequency','dsa_xor','dsa_bitmask','dsa_fibonacci','dsa_grid_paths','dsa_stairs','dsa_knapsack','dsa_tree_nodes','dsa_tree_edges','dsa_complete_edges','dsa_heap_parent','dsa_hash_bucket','dsa_binary_steps','c_modulo','c_pointer_offset','c_string_size','c_unsigned','cpp_vector_size','cpp_pass_value','cpp_virtual','python_floor','python_range','python_dict','python_negative_index','java_division','java_remainder','java_array_length','java_static','sql_distinct','sql_cross','sql_union_all','sql_offset','db_cartesian','os_page_offset','os_page_number','os_semaphore','dsa_xor','dsa_fibonacci','dsa_grid_paths','dsa_stairs','dsa_knapsack','dsa_tree_nodes','dsa_tree_edges','dsa_complete_edges','dsa_heap_parent','dsa_hash_bucket','dsa_binary_steps','c_modulo','c_pointer_offset','c_string_size','c_unsigned','cpp_vector_size','cpp_pass_value','cpp_virtual','python_floor','python_range','python_dict','python_negative_index','java_division','java_remainder','java_array_length','java_static','sql_distinct','sql_cross','sql_union_all','sql_offset','db_cartesian','os_page_offset','os_page_number','os_semaphore','cn_frames','cn_routing','ct_implication','ct_de_morgan','ct_idempotence','pseudo_while','pseudo_for','pseudo_function','pseudo_recursion','dsa_longest_path','dsa_lis','dsa_edit_distance','dsa_subset_sum','dsa_partition','dsa_weighted_interval','dsa_gcd_steps','dsa_euclid','dsa_modpow','c_bitset','cpp_template','python_listcomp','java_interface','sql_window','sql_having','db_index','os_deadlock','cn_packet_loss','cn_window','ct_luhn','ct_parity','pseudo_array','pseudo_matrix','dsa_deque','dsa_palindrome','dsa_anagram','dsa_majority','dsa_rotation','dsa_reverse','dsa_intersection','dsa_union','dsa_complement'] as const;
const explicit: Record<string,string> = Object.fromEntries(families.map(f => [`studio_${f}_v1`,f]));
export function InteractiveLaboratoryPage({lessonId,stepData}:Props) {
  const transport = useCallback(async (path:string,body:Record<string,unknown>) => {
    if(path==="/api/start") return api.learningStudio.start(body as {family:string});
    if(path==="/api/action") return api.learningStudio.action(body as {session:string;action:string;value?:unknown;idempotency_key?:string});
    throw new Error("Unknown Studio command");
  },[]);
  const family=explicit[stepData.simulationEngineId??""];
  if(!family) return <section role="alert"><h2>{stepData.title}</h2><p>This lesson does not have a matching Studio capability. Use the existing verified lesson renderer.</p></section>;
  return <section><StudioBridge key={`${lessonId}:${family}`} transport={transport} initialFamily={family}/></section>;
}
export default InteractiveLaboratoryPage;
