// Inserted in the pinned playground runner at build time. This slot holds
// only a pristine Java 21 VM. Taking it is irreversible, including on error.
struct PreparedVm {
    vm: Arc<VM>,
    memory: Memory,
    input: Arc<Mutex<io::Cursor<Vec<u8>>>>,
    output_id: Arc<AtomicU32>,
}

#[cfg(target_family = "wasm")]
static PREPARED: wasm_state::WasmGlobal<RefCell<Option<PreparedVm>>> =
    wasm_state::WasmGlobal::new(RefCell::new(None));
#[cfg(not(target_family = "wasm"))]
thread_local! {
    static PREPARED: RefCell<Option<PreparedVm>> = const { RefCell::new(None) };
}

async fn prepare_vm(paths: &RuntimePaths) -> Result<PreparedVm, Box<dyn std::error::Error>> {
    let memory = Memory::new("bountyforge-execution");
    let input = Arc::new(Mutex::new(io::Cursor::new(Vec::<u8>::new())));
    let output_id = Arc::new(AtomicU32::new(0));
    let written = Arc::new(AtomicUsize::new(0));
    let config = configuration(&output_id, &written, paths)
        .stdin(input.clone())
        .main_class("Main")
        .class_path(ClassPath::new(vec![ClassPathEntry::Memory(memory.clone())]))
        .max_heap_size(64 * 1024 * 1024)
        .max_metaspace_size(32 * 1024 * 1024)
        .build()?;
    let vm = VM::new(config).await?;
    Ok(PreparedVm { vm, memory, input, output_id })
}
