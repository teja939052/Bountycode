const CAP = 65536;
const send = self.postMessage.bind(self);
let started = false;
self.onmessage = async ({data:{language,code,stdin}}) => {
  if (started) return;
  started = true;
  const start = performance.now();
  let stdout = "", stderr = "", size = 0;
  const append = (stream, value) => {
    size += value.length;
    if (size > CAP) throw new Error("Output limit exceeded");
    if (stream === "stdout") stdout += value; else stderr += value;
  };
  const result = (exit_code, compile_error) => send({type:"result", result:{
    success: exit_code === 0 && !compile_error, stdout, stderr, exit_code,
    ...(compile_error ? {compile_error:compile_error.slice(0,CAP)} : {}),
    execution_time:(performance.now()-start)/1000
  }});
  let running = false;
  try {
    if (language === "python") {
      const {loadPyodide} = await import("./vendor/pyodide/pyodide.mjs");
      const py = await loadPyodide({indexURL:new URL("./vendor/pyodide/", import.meta.url).href});
      const bytes = new TextEncoder().encode(stdin);
      let offset = 0;
      py.setStdin({read(buffer) {
        const chunk = bytes.subarray(offset, offset+buffer.length);
        buffer.set(chunk); offset += chunk.length; return chunk.length;
      }});
      const out = new TextDecoder(), err = new TextDecoder();
      py.setStdout({write(buffer){append("stdout",out.decode(buffer,{stream:true}));return buffer.length;}});
      py.setStderr({write(buffer){append("stderr",err.decode(buffer,{stream:true}));return buffer.length;}});
      // Guest Python can bridge to JS. No credentials live on this origin; additionally
      // disable network, persistent storage and nested-worker entry points after initialization.
      for (const key of ["fetch","XMLHttpRequest","WebSocket","EventSource","WebTransport","Worker","SharedWorker","BroadcastChannel","indexedDB","caches","importScripts","postMessage"]) {
        try { Object.defineProperty(self,key,{value:undefined,writable:false,configurable:false}); } catch { /* CSP remains the network boundary */ }
      }
      running = true; send({type:"running"});
      try {
        // Compile explicitly, then execute in fresh Python globals.
        py.globals.set("__bf_source", code);
        const compiled = py.runPython("compile(__bf_source, '<student>', 'exec')");
        py.globals.set("__bf_compiled", compiled);
        try { await py.runPythonAsync("exec(__bf_compiled, {'__name__': '__main__'})"); }
        finally { compiled.destroy(); }
        append("stdout",out.decode()); append("stderr",err.decode()); result(0);
      } catch(error) {
        const message = String(error);
        if (/SyntaxError|IndentationError|TabError/.test(message)) result(1,message);
        else { stderr = (stderr+"\n"+message).slice(0,CAP); result(1); }
      }
    } else if (language === "c" || language === "cpp") {
      const [{compile},{WASI,File,OpenFile,ConsoleStdout}] = await Promise.all([
        import("./vendor/browsercc/dist/index.js"), import("./vendor/wasi/dist/index.js")
      ]);
      const build = await compile({source:code,fileName:language==="c"?"main.c":"main.cpp",
        flags:language==="c"?["-std=c17","-O0","-Wl,--max-memory=67108864"]:["-std=c++17","-O0","-fno-exceptions","-Wl,--max-memory=67108864"]});
      if (!build.module) { result(1,build.compileOutput||"Compilation failed"); return; }
      const out = new TextDecoder(), err = new TextDecoder();
      const fds = [new OpenFile(new File(new TextEncoder().encode(stdin))),
        new ConsoleStdout(b=>append("stdout",out.decode(b,{stream:true}))),
        new ConsoleStdout(b=>append("stderr",err.decode(b,{stream:true})))];
      const wasi = new WASI([],[],fds);
      const instance = await WebAssembly.instantiate(build.module,{wasi_snapshot_preview1:wasi.wasiImport});
      running = true; send({type:"running"});
      const status = wasi.start(instance);
      append("stdout",out.decode()); append("stderr",err.decode());
      result(typeof status==="number"?status:0);
    } else send({type:"unavailable"});
  } catch(error) {
    if (running) { stderr=(stderr+"\n"+String(error)).slice(0,CAP); result(1); }
    else if (language === "c" || language === "cpp") result(1,String(error));
    else send({type:"unavailable"});
  }
};
