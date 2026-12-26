export type Subtask = { id: string; label: string; dependsOn: string[] };

export function missingDependencies(tasks: readonly Subtask[], order: readonly string[], id: string): string[] {
  const task = tasks.find(t => t.id === id);
  return task ? task.dependsOn.filter(dep => !order.includes(dep)) : [];
}

export function validDecomposition(tasks: readonly Subtask[], order: readonly string[]): boolean {
  const ids = new Set(tasks.map(t => t.id));
  if (ids.size !== tasks.length || order.length !== tasks.length || new Set(order).size !== order.length) return false;
  const seen = new Set<string>();
  for (const id of order) {
    const task = tasks.find(t => t.id === id);
    if (!task || task.dependsOn.some(dep => !seen.has(dep))) return false;
    seen.add(id);
  }
  return true;
}
