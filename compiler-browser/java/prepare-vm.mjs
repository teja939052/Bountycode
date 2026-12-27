import {readFileSync, writeFileSync} from "node:fs";
import assert from "node:assert/strict";

export function prepareVm(path, {warmStandardLibrary = false} = {}) {
  let src = readFileSync(path,"utf8").replaceAll("\r\n","\n");
  let insert = readFileSync(new URL("./prepared-vm.rs",import.meta.url),"utf8");
  if (warmStandardLibrary) {
    const marker = "    Ok(PreparedVm {";
    assert.equal(insert.split(marker).length,2);
    insert = insert.replace(marker,`    // Initialize only JDK classes, before mounting any student bytecode or stdin.
    // The temporary scanner reads an independent empty String and is closed.
    vm.class("java.lang.invoke.StringConcatFactory").await?;
    let scanner = vm.object("java.util.Scanner", "Ljava/lang/String;", &[""]).await?;
    vm.try_invoke("java.util.Scanner", "hasNextInt()Z", &[scanner.clone()]).await?;
    vm.invoke("java.util.Scanner", "close()V", &[scanner]).await?;
` + marker);
  }
  const begin = src.indexOf("    if request.action == Action::Run && !request.class_bytes.is_empty() {");
  const end = src.indexOf('        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-vm-ready"}))?;',begin);
  assert(begin>0 && end>begin && src.includes("enum Action {\n    Compile,"));
  const branch = src.slice(begin,end);
  const before = branch.indexOf("        let output_id =");
  assert(before>0 && branch.includes("262144") && branch.includes("max_heap_size(64 * 1024 * 1024)") &&
    branch.includes("max_metaspace_size(32 * 1024 * 1024)"));
  src = src.slice(0,begin) + `    if request.action == Action::Prepare {
        if id != 0 || request.java_version != 21 || request.class_name != "Main"
            || !request.source.is_empty() || !request.stdin.is_empty() || !request.class_bytes.is_empty()
            || PREPARED.with(|slot| slot.borrow().is_some()) {
            return Err("Invalid JVM preparation".into());
        }
        let pristine = prepare_vm(paths).await?;
        PREPARED.with(|slot| *slot.borrow_mut() = Some(pristine));
        emit(&json!({"id": id, "type": "done", "exitCode": 0}))?;
        return Ok(());
    }
` + branch.slice(0,before) + `        if request.java_version != 21 || request.class_name != "Main" || id == 0 {
            return Err("Expected Java 21 Main".into());
        }
        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-vm-init"}))?;
        let prepared = PREPARED.with(|slot| slot.borrow_mut().take());
        let state = match prepared {
            Some(state) => {
                emit(&json!({"id": id, "type": "worker-stage", "stage": "pristine-vm-claimed"}))?;
                state
            },
            None => prepare_vm(paths).await?,
        };
        state.output_id.store(id, Ordering::Relaxed);
        *state.input.lock().await = io::Cursor::new(request.stdin.as_bytes().to_vec());
        for bytecode in &request.class_bytes { state.memory.add_class(bytecode).await?; }
        let vm = state.vm;
` + src.slice(end);
  writeFileSync(path,src.replace("enum Action {","enum Action {\n    Prepare,")+"\n"+insert);
}
