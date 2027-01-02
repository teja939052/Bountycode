// Experimental empty-JVM preparation. Apply only to the pinned split runner,
// after resource limits and stage markers. Never reuse a VM that ran a guest.
export function patchPrimeExecution(source) {
  function replace(before, after) {
    if (source.split(before).length !== 2) throw Error("Java prime VM patch anchor changed");
    source = source.replace(before, after);
  }
  replace("enum Action {\n    Compile,", 'enum Action {\n    #[serde(rename = "prepare-execution")]\n    PrepareExecution,\n    Compile,');
  replace("struct CompilerSession {", `struct PreparedExecution {
    vm: Arc<VM>,
    memory: Memory,
    stdin: Arc<Mutex<io::Cursor<Vec<u8>>>>,
    output_id: Arc<AtomicU32>,
    written: Arc<AtomicUsize>,
}

struct CompilerSession {`);
  replace('#[cfg(not(target_family = "wasm"))]\nthread_local! {', `#[cfg(target_family = "wasm")]
static PREPARED_EXECUTION: wasm_state::WasmGlobal<RefCell<Option<PreparedExecution>>> =
    wasm_state::WasmGlobal::new(RefCell::new(None));

#[cfg(not(target_family = "wasm"))]
thread_local! {
    static PREPARED_EXECUTION: RefCell<Option<PreparedExecution>> = const { RefCell::new(None) };`);
  replace("pub fn shutdown() {", `pub fn shutdown() {
    let prepared = PREPARED_EXECUTION.with(|cell| {
        let mut slot = cell.try_borrow_mut().ok()?;
        slot.take()
    });
    drop(prepared);`);
  replace('        return Err("Unsupported Java version".into());\n    }\n    let id = request.id;', `        return Err("Unsupported Java version".into());
    }
    let id = request.id;
    if request.action == Action::PrepareExecution {
        if id != 0 || request.language != Language::Java || request.java_version != 21
            || request.class_name != "Main" || !request.source.is_empty()
            || !request.stdin.is_empty() || !request.class_bytes.is_empty()
            || !request.files.is_empty() || request.include_bytecode || request.include_jar
            || request.include_dependencies || request.measure_collections || request.emit_class_files
            || PREPARED_EXECUTION.with(|cell| cell.borrow().is_some())
            || COMPILER.with(|cell| cell.borrow().is_some())
            || SHELL.with(|cell| cell.borrow().is_some())
        {
            return Err("Invalid empty JVM preparation request".into());
        }
        let output_id = Arc::new(AtomicU32::new(id));
        let written = Arc::new(AtomicUsize::new(0));
        let stdin = Arc::new(Mutex::new(io::Cursor::new(Vec::<u8>::new())));
        let memory = Memory::new("bountyforge-execution");
        let config = configuration(&output_id, &written, paths)
            .stdin(stdin.clone())
            .main_class("Main")
            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory.clone())]))
            .max_heap_size(64 * 1024 * 1024)
            .max_metaspace_size(32 * 1024 * 1024)
            .build()?;
        let vm = VM::new(config).await?;
        PREPARED_EXECUTION.with(|cell| *cell.borrow_mut() = Some(PreparedExecution {
            vm, memory, stdin, output_id, written,
        }));
        emit(&json!({"id": id, "type": "done", "exitCode": 0}))?;
        return Ok(());
    }
    if PREPARED_EXECUTION.with(|cell| cell.borrow().is_some())
        && (request.action != Action::Run || request.language != Language::Java
            || request.java_version != 21 || request.class_name != "Main"
            || request.class_bytes.is_empty() || !request.source.is_empty()
            || !request.files.is_empty() || id == 0)
    {
        return Err("Prepared JVM accepts only one split Java 21 execution".into());
    }`);
  const cold = `        let output_id = Arc::new(AtomicU32::new(id));
        let written = Arc::new(AtomicUsize::new(0));
        let memory = Memory::new("bountyforge-execution");
        for bytecode in &request.class_bytes { memory.add_class(bytecode).await?; }
        let config = configuration(&output_id, &written, paths)
            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))
            .main_class(&request.class_name)
            .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory)]))
            .max_heap_size(64 * 1024 * 1024)
            .max_metaspace_size(32 * 1024 * 1024)
            .build()?;
        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-vm-init"}))?;
        let vm = VM::new(config).await?;
        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-vm-ready"}))?;`;
  replace(cold, `        // Remove the pristine VM from its slot BEFORE loading any student
        // classes. It cannot be returned to the spare pool, even on failure.
        let prepared = PREPARED_EXECUTION.with(|cell| cell.borrow_mut().take());
        let vm = if let Some(prepared) = prepared {
            for bytecode in &request.class_bytes { prepared.memory.add_class(bytecode).await?; }
            *prepared.stdin.lock().await = io::Cursor::new(request.stdin.as_bytes().to_vec());
            prepared.output_id.store(id, Ordering::Relaxed);
            prepared.written.store(0, Ordering::Relaxed);
            emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-vm-prepared"}))?;
            prepared.vm
        } else {
${cold.split("\n").map(line => "    " + line).join("\n")}
            vm
        };`);
  return source;
}
