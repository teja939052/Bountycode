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

// Optional JS-only dependency repair. Match the pinned Patches.java exactly.
export const scopeListenerPath=stem+"Patches.java";
export function preserveScopeListeners(source){
 source=once(source,"        host.add(this);\n","        host.add(this);\n        host.add(new ScopeListenerDependencies());\n        host.addVirtualMethods(ref -> ref.getDescriptor().equals(ADDED) || ref.getDescriptor().equals(REMOVED));\n");
 const anchor="    private void transformAnnotationProxyMaker(";
 return once(source,anchor,"\n// TeaVM JS dependency-analysis repair for javac's real weak scope listeners.\n// Only build-time reachability is affected. No runtime behavior or student code changes.\n    private static final String SCOPE = \"com.sun.tools.javac.code.Scope\";\n    private static final String LISTENERS = SCOPE + \"$ScopeListenerList\";\n    private static final String LISTENER = SCOPE + \"$ScopeListener\";\n    private static final ValueType SYMBOL_TYPE = ValueType.object(\"com.sun.tools.javac.code.Symbol\");\n    private static final ValueType SCOPE_TYPE = ValueType.object(SCOPE);\n    private static final MethodDescriptor ADDED = new MethodDescriptor(\"symbolAdded\",\n            SYMBOL_TYPE, SCOPE_TYPE, ValueType.VOID);\n    private static final MethodDescriptor REMOVED = new MethodDescriptor(\"symbolRemoved\",\n            SYMBOL_TYPE, SCOPE_TYPE, ValueType.VOID);\n\n    private static final class ScopeListenerDependencies\n            extends org.teavm.dependency.AbstractDependencyListener {\n        private org.teavm.dependency.DependencyNode registered;\n        private org.teavm.dependency.DependencyNode symbols;\n        private org.teavm.dependency.DependencyNode scopes;\n\n        @Override\n        public void started(org.teavm.dependency.DependencyAgent agent) {\n            registered = agent.createNode();\n            symbols = agent.createNode();\n            scopes = agent.createNode();\n            registered.addConsumer(type -> {\n                if (!(type.getValueType() instanceof ValueType.Object concrete)\n                        || !agent.getClassHierarchy().isSuperType(\n                                LISTENER, concrete.getClassName(), false)) {\n                    return;\n                }\n                retain(agent, concrete.getClassName(), type, ADDED);\n                retain(agent, concrete.getClassName(), type, REMOVED);\n            });\n        }\n\n        private void retain(org.teavm.dependency.DependencyAgent agent, String className,\n                org.teavm.dependency.DependencyType receiver, MethodDescriptor descriptor) {\n            var target = agent.getClassHierarchy().resolve(className, descriptor);\n            if (target == null || target.getModifiers().contains(\n                    org.teavm.model.ElementModifier.ABSTRACT)) {\n                throw new IllegalStateException(\"Cannot resolve registered scope listener: \"\n                        + className + \".\" + descriptor);\n            }\n            var callback = agent.linkMethod(target.getReference());\n            callback.getVariable(0).propagate(receiver);\n            symbols.connect(callback.getVariable(1));\n            scopes.connect(callback.getVariable(2));\n            callback.use();\n            System.out.println(\"BountyForge retain scope listener: \" + target.getReference());\n        }\n\n        @Override\n        public void methodReached(org.teavm.dependency.DependencyAgent agent,\n                org.teavm.dependency.MethodDependency method) {\n            var ref = method.getReference();\n            if (ref.getClassName().equals(LISTENERS)) {\n                if (ref.getDescriptor().equals(new MethodDescriptor(\"add\",\n                        ValueType.object(LISTENER), ValueType.VOID))) {\n                    method.getVariable(1).connect(registered);\n                } else if (ref.getDescriptor().equals(new MethodDescriptor(\"walkReferences\",\n                        SYMBOL_TYPE, SCOPE_TYPE, ValueType.BOOLEAN, ValueType.VOID))) {\n                    method.getVariable(1).connect(symbols);\n                    method.getVariable(2).connect(scopes);\n                }\n            }\n            // Native WeakReference.get() is opaque to the ordinary analyzer.\n            // Supplement its possible result types with actual listener registrations.\n            // This is a conservative build-time overapproximation, not a runtime cast.\n            if ((ref.getClassName().equals(\"java.lang.ref.WeakReference\")\n                    || ref.getClassName().equals(\"java.lang.ref.Reference\"))\n                    && ref.getDescriptor().equals(new MethodDescriptor(\"get\",\n                            ValueType.object(\"java.lang.Object\"))) && method.getResult() != null) {\n                registered.connect(method.getResult());\n            }\n        }\n    }\n"+"\n"+anchor);
}
