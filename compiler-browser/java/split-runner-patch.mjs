// Shared pure Rust-source patches. The normal host build and pinned-source
// qualification both call these exact functions, in the same order.
function edit(source, patch) {
  const replaceOnce=(oldValue,newValue)=>{
    const candidates=[oldValue,oldValue.replace(/\n/g,"\r\n")];
    const match=candidates.find(candidate=>source.split(candidate).length===2);
    if(!match)throw Error("Upstream Java runner patch anchor changed");
    source=source.replace(match,newValue);
  };
  patch(replaceOnce);
  return source;
}

export function patchRunnerStdin(source) {
  return edit(source,replaceOnce=>{
    const rustSource=source;
    if(!rustSource.includes("stdin: String")) replaceOnce("    source: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,",
      "    source: String,\n    #[serde(default)]\n    stdin: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,");
    if(!rustSource.includes("request.stdin.as_bytes()")) replaceOnce("        let config = configuration(&output_id, &written, paths)\n            .main_class(&request.class_name)",
      "        let config = configuration(&output_id, &written, paths)\n            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))\n            .main_class(&request.class_name)");
  });
}

export function patchRunnerSplit(source) {
  return edit(source,replaceOnce=>{
    replaceOnce("    stdin: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,","    stdin: String,\n    #[serde(default)]\n    class_bytes: Vec<Vec<u8>>,\n    #[serde(default)]\n    emit_class_files: bool,\n    #[serde(default)]\n    files: Vec<SourceFile>,");
    replaceOnce('    emit(&json!({"id": id, "type": "phase", "phase": "compiling"}))?;',[
      '    if request.action == Action::Run && !request.class_bytes.is_empty() {',
      '        if request.class_bytes.len() > 256 || request.class_bytes.iter().map(Vec::len).sum::<usize>() > 262144 {',
      '            return Err("Compiled classes exceed browser practice limits".into());',
      '        }',
      '        let output_id = Arc::new(AtomicU32::new(id));',
      '        let written = Arc::new(AtomicUsize::new(0));',
      '        let memory = Memory::new("bountyforge-execution");',
      '        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }',
      '        let config = configuration(&output_id, &written, paths)',
      '            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))',
      '            .main_class(&request.class_name)',
      '            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory)]))',
      '            .build()?;',
      '        let vm = VM::new(config).await?;',
      '        emit(&json!({"id": id, "type": "phase", "phase": "running"}))?;',
      '        if let Err(error) = vm.invoke_main(&[] as &[&str]).await {',
      '            return report_vm_error(id, &vm, error).await;',
      '        }',
      '        emit(&json!({"id": id, "type": "done", "exitCode": 0}))?;',
      '        return Ok(());',
      '    }',
      '    emit(&json!({"id": id, "type": "phase", "phase": "compiling"}))?;'
    ].join("\n"));
    replaceOnce('    if request.include_bytecode {',[
      '    if request.action == Action::Compile && request.emit_class_files {',
      '        if classes.len() > 256 || classes.iter().map(|(_, bytes)| bytes.len()).sum::<usize>() > 262144 {',
      '            return Err("Compiled classes exceed browser practice limits".into());',
      '        }',
      '        let bytes: Vec<&[u8]> = classes.iter().map(|(_, bytes)| bytes).collect();',
      '        emit(&json!({"id": id, "type": "class-files", "classes": bytes}))?;',
      '    }',
      '    if request.include_bytecode {'
    ].join("\n"));
  });
}

export function patchRunnerLimits(source) {
  return edit(source,replaceOnce=>{
    // The compiler and disposable execution VM have separate managed budgets.
    // These do not cap all browser allocations or WASM linear memory.
    replaceOnce("let config = configuration(&id, &written, paths).build()?;",
      "let config = configuration(&id, &written, paths).max_heap_size(256 * 1024 * 1024).max_metaspace_size(128 * 1024 * 1024).build()?;");
    const boundary='        let config = configuration(&output_id, &written, paths)\n            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))\n            .main_class(&request.class_name)\n            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory)]))';
    // The split branch has a unique preceding class-byte loading loop.
    replaceOnce('        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }\n'+boundary,
      '        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }\n'+boundary+'\n            .max_heap_size(64 * 1024 * 1024)\n            .max_metaspace_size(32 * 1024 * 1024)');
  });
}

export function patchRunnerStages(source) {
  return edit(source,replaceOnce=>{
    replaceOnce("use std::sync::Arc;","use std::sync::Arc;");
    replaceOnce(
      "    let previous = COMPILER.with(|cell| cell.borrow_mut().take());",
      "    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-session\"}))?;\n    let previous = COMPILER.with(|cell| cell.borrow_mut().take());");
    replaceOnce(
      "    let session = match previous {\n        Some(session) if session.version == request.java_version => session,\n        _ => new_compiler(request, paths).await?,\n    };",
      "    let session = match previous {\n        Some(session) if session.version == request.java_version => {\n            emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-reused\"}))?;\n            session\n        }\n        _ => {\n            emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-created\"}))?;\n            new_compiler(request, paths).await?\n        }\n    };\n    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"compiler-ready\"}))?;");
    replaceOnce(
      "    emit(&json!({\"id\": id, \"type\": \"compiled\", \"classes\": classes.len()}))?;",
      "    emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"javac-complete\"}))?;\n    emit(&json!({\"id\": id, \"type\": \"compiled\", \"classes\": classes.len()}))?;");
    replaceOnce(
      "        let vm = VM::new(config).await?;\n        emit(&json!({\"id\": id, \"type\": \"phase\", \"phase\": \"running\"}))?;",
      "        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-vm-init\"}))?;\n        let vm = VM::new(config).await?;\n        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-vm-ready\"}))?;\n        emit(&json!({\"id\": id, \"type\": \"phase\", \"phase\": \"running\"}))?;");
    replaceOnce(
      "        emit(&json!({\"id\": id, \"type\": \"done\", \"exitCode\": 0}))?;",
      "        emit(&json!({\"id\": id, \"type\": \"worker-stage\", \"stage\": \"execution-complete\"}))?;\n        emit(&json!({\"id\": id, \"type\": \"done\", \"exitCode\": 0}))?;");
  });
}
