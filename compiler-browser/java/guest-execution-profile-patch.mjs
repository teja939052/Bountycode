// Loopback-only diagnostic on the pinned disposable-guest runner.
// The upstream VM records actual per-method entry deltas, not per-method
// wall time, instruction counts, source-level traces, or a speed qualification.
const anchor = `        emit(&json!({"id": id, "type": "phase", "phase": "running"}))?;
        if let Err(error) = vm.invoke_main(&[] as &[&str]).await {
            return report_vm_error(id, &vm, error).await;
        }
        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-complete"}))?;`;

export function patchGuestExecutionProfile(source) {
  if (source.split(anchor).length !== 2) throw Error("Java guest profile patch anchor changed");
  return source.replace(anchor, `        emit(&json!({"id": id, "type": "phase", "phase": "running"}))?;
        let checkpoint = vm.execution_profile_checkpoint("bountyforge-guest-main");
        let execution_result = vm.invoke_main(&[] as &[&str]).await;
        match vm.execution_profile_since(checkpoint) {
            Ok(mut interval) => {
                let recorded = interval.methods.len();
                let entries = |i: u64, n: u64, c: u64| i.saturating_add(n).saturating_add(c);
                let interpreter_entries: u64 = interval.methods.iter().map(|m| m.activity.interpreter_entries).sum();
                let intrinsic_entries: u64 = interval.methods.iter().map(|m| m.activity.intrinsic_entries).sum();
                let compiled_entries: u64 = interval.methods.iter().map(|m| m.activity.compiled_entries).sum();
                let entrypoint_entries: u64 = interval.methods.iter()
                    .filter(|m| m.activity.class == "Main" && m.activity.name == "main" && m.activity.descriptor == "([Ljava/lang/String;)V")
                    .map(|m| entries(m.activity.interpreter_entries, m.activity.intrinsic_entries, m.activity.compiled_entries)).sum();
                interval.methods.sort_unstable_by_key(|m| std::cmp::Reverse(entries(m.activity.interpreter_entries, m.activity.intrinsic_entries, m.activity.compiled_entries)));
                let top: Vec<_> = interval.methods.iter().take(24).filter(|m| entries(m.activity.interpreter_entries, m.activity.intrinsic_entries, m.activity.compiled_entries) > 0)
                    .map(|m| {
                        let a = &m.activity;
                        // Do not export VM addresses or any argument/result values.
                        json!({"class": a.class.chars().take(160).collect::<String>(),
                            "name": a.name.chars().take(96).collect::<String>(),
                            "descriptor": a.descriptor.chars().take(160).collect::<String>(),
                            "interpreterEntries": a.interpreter_entries, "intrinsicEntries": a.intrinsic_entries,
                            "compiledEntries": a.compiled_entries})
                    }).collect();
                emit(&json!({"id": id, "type": "execution-method-profile", "diagnosticOnly": true,
                    "qualification": false, "scope": "guest-main", "executionCompleted": execution_result.is_ok(),
                    "recordedMethods": recorded, "recordCap": 8192, "possiblyTruncated": recorded >= 8192,
                    "interpreterEntries": interpreter_entries, "intrinsicEntries": intrinsic_entries,
                    "compiledEntries": compiled_entries, "entrypointEntries": entrypoint_entries, "top": top}))?;
            }
            Err(_) => emit(&json!({"id": id, "type": "execution-method-profile", "diagnosticOnly": true,
                "qualification": false, "scope": "guest-main", "executionCompleted": execution_result.is_ok(),
                "profileError": true}))?,
        }
        if let Err(error) = execution_result {
            return report_vm_error(id, &vm, error).await;
        }
        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-complete"}))?;`);
}
