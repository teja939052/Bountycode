// Compile-only projection of the exact pinned upstream TeaVM javac sources.
// Never stub backend natives or modify javac semantics to make a build pass.
export const PIN="87a3a42e47e593bf8f2e8dd5aea341df157a04df";
const stem="compiler/src/main/java/org/teavm/javac/";
export const files=[stem+"Compiler.java",stem+"CompilerLib.java","compiler/build.gradle"];
function once(source,before,after=""){
 if(source.split(before).length!==2)throw Error("TeaVM compile-only anchor changed: "+before.slice(0,80));
 return source.replace(before,after);
}
function removeBetween(source,first,next){
 const a=source.indexOf(first),b=source.indexOf(next,a+first.length);
 if(a<0||b<0||source.indexOf(first,a+1)!==-1||source.indexOf(next,b+1)!==-1)throw Error("TeaVM method boundary changed: "+first);
 return source.slice(0,a)+source.slice(b);
}
export function projectCompileOnly(input,{disableLambdaDeduplication=false}={}){
 let compiler=input[files[0]],lib=input[files[1]],gradle=input[files[2]];
 compiler=removeBetween(compiler,"    @JSExport\n    public boolean generateWebAssembly(","    @JSExport\n    public ListenerRegistration onDiagnostic(");
 compiler=removeBetween(compiler,"    @JSExport\n    public Int8Array getWebAssemblyOutputFile(","    private FileData addFile(Map<String, FileData> files, String name, Int8Array content)");
 compiler=removeBetween(compiler,"    @JSExport\n    public void setTeaVMClasslib(","    @JSExport\n    public void clearInputClassFiles(");
 for(const field of [
  "    private final Map<String, FileData> teavmClasslibFiles = new LinkedHashMap<>();\n",
  "    private final Map<String, FileData> wasmOutputFiles = new LinkedHashMap<>();\n",
  "    private ResourceProvider resourceProvider;\n",
  "    private ClassHolderSource classSource;\n"
 ])compiler=once(compiler,field);
 for(const name of ["org.teavm.backend.wasm.WasmDebugInfoLocation","org.teavm.backend.wasm.WasmGCTarget","org.teavm.classlib.impl.JCLPlugin","org.teavm.jso.core.JSObjects","org.teavm.jso.impl.JSOPlugin","org.teavm.model.ClassHolderSource","org.teavm.model.ReferenceCache","org.teavm.parsing.ClasspathClassHolderSource","org.teavm.parsing.CompositeClassHolderSource","org.teavm.parsing.resource.CompositeResourceProvider","org.teavm.parsing.resource.ResourceProvider","org.teavm.platform.plugin.PlatformPlugin","org.teavm.vm.TeaVMBuilder","org.teavm.vm.TeaVMOptimizationLevel"])compiler=once(compiler,"import "+name+";\n");
 // The pinned OpenJDK 21 LambdaToMethod recognizes this internal option.
 // Disable only optional lambda body deduplication, not translation or metadata.
 if(disableLambdaDeduplication)compiler=once(compiler,
  "        var context = new Context();\n",
  "        var context = new Context();\n        com.sun.tools.javac.util.Options.instance(context).put(\"deduplicateLambdas\", \"false\");\n");
 lib=once(lib,"\n    @JSExport\n    public static void installWorker() {\n        new Worker(new Compiler());\n    }\n");
 // The original playground Worker directly invokes the deleted nested compiler.
 // It is not used by the BountyForge adapter, so exclude it at Java compile time.
 gradle=once(gradle,"sourceSets {\n    classlibEmu {\n    }\n}","sourceSets {\n    main {\n        java {\n            exclude 'org/teavm/javac/Worker.java'\n        }\n    }\n    classlibEmu {\n    }\n}");
 for(const method of ["addSourceFile","clearSourceFiles","clearInputClassFiles","clearOutputFiles","setSdk","onDiagnostic","compile","listOutputFiles","getOutputFile"]){
  if(!new RegExp("\\b"+method+"\\(").test(compiler))throw Error("Required compiler API missing: "+method);
 }
 if(/generateWebAssembly|WasmGCTarget|TeaVMBuilder|wasmOutputFiles|teavmClasslibFiles/.test(compiler)||/installWorker|new Worker/.test(lib))throw Error("Nested backend remains reachable");
 return {[files[0]]:compiler,[files[1]]:lib,[files[2]]:gradle};
}

// Optional JS-only repair based on upstream WeakReference dependency fix.
export const scopeListenerPath=stem+"Patches.java";
export function repairWeakReferenceDependencies(source){
 if(source.includes("class WeakReferenceDependencies"))throw Error("WeakReference dependency repair already applied");
 source=once(source,"        host.add(this);\n","        host.add(this);\n        host.add(new WeakReferenceDependencies());\n");
 const anchor="    private void transformAnnotationProxyMaker(";
 return once(source,anchor,"\n// Supplement the old JavaScript WeakReference intrinsic dependency edges.\n// Upstream corrected the referent/queue argument mix-up in commit\n// ada75600db93719f4c29c1fd5db54d04bebefe43 (2025-10-12).\n// This uses the earlier dependency API and does not change runtime references.\n// It adds the missing referent edge; it does not replace TeaVM's queue analyzer.\n    private static final class WeakReferenceDependencies\n            extends org.teavm.dependency.AbstractDependencyListener {\n        @Override\n        public void methodReached(org.teavm.dependency.DependencyAgent agent,\n                org.teavm.dependency.MethodDependency method) {\n            if (!method.getMethod().getOwnerName().equals(\"java.lang.ref.WeakReference\")) {\n                return;\n            }\n            switch (method.getMethod().getName()) {\n                case \"<init>\":\n                    if (method.getParameterCount() == 3) {\n                        var field = agent.linkField(new org.teavm.model.FieldReference(\n                                \"java.lang.ref.WeakReference\", \"value\"));\n                        method.getVariable(1).connect(field.getValue());\n                        System.out.println(\"BountyForge WeakReference referent dependency connected\");\n                    }\n                    break;\n                case \"get\":\n                    var field = agent.linkField(new org.teavm.model.FieldReference(\n                            \"java.lang.ref.WeakReference\", \"value\"));\n                    field.getValue().connect(method.getResult());\n                    System.out.println(\"BountyForge WeakReference get dependency connected\");\n                    break;\n                default:\n                    break;\n            }\n        }\n    }\n"+"\n"+anchor);
}


// Optional candidate: native browser inflates the exact verified gzip SDK.
// Keep the original compressed entry point and the same archive reader and
// classfile mapping; do not change javac, supported classes or diagnostics.
export const sdkArchivePath=stem+"ArchiveReader.java";
export function nativeSdkInflateProjection(compiler,archive){
 compiler=once(compiler,
  "    @JSExport\n    public void setSdk(Int8Array content) throws IOException {\n        try (var input = new ArchiveReader(new ByteArrayInputStream(content.copyToJavaArray()))) {",
  "    @JSExport\n    public void setSdk(Int8Array content) throws IOException {\n        installSdk(content, true);\n    }\n\n    @JSExport\n    public void setSdkDecoded(Int8Array content) throws IOException {\n        installSdk(content, false);\n    }\n\n    private void installSdk(Int8Array content, boolean compressed) throws IOException {\n        try (var input = new ArchiveReader(new ByteArrayInputStream(content.copyToJavaArray()), compressed)) {");
 archive=once(archive,
  "    public ArchiveReader(InputStream input) throws IOException {\n        this.input = new DataInputStream(new GZIPInputStream(input));\n    }",
  "    public ArchiveReader(InputStream input) throws IOException {\n        this(input, true);\n    }\n\n    public ArchiveReader(InputStream input, boolean compressed) throws IOException {\n        this.input = new DataInputStream(compressed ? new GZIPInputStream(input) : input);\n    }");
 return {[files[0]]:compiler,[sdkArchivePath]:archive};
}
