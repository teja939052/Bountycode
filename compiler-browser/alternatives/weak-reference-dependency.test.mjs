import {test} from "node:test";
import assert from "node:assert/strict";
import {repairWeakReferenceDependencies} from "./teavm-compile-only-patch.mjs";

const original="public class Patches {\n    public void install(TeaVMHost host) {\n        host.add(this);\n    }\n    private void transformAnnotationProxyMaker(ClassHolder cls) {}\n}\n";
test("adds the upstream referent dependency without the failed APIs",()=>{
 const projected=repairWeakReferenceDependencies(original);
 assert.match(projected,/host\.add\(new WeakReferenceDependencies\(\)\);/);
 assert.match(projected,/method\.getVariable\(1\)\.connect\(field\.getValue\(\)\)/);
 assert.match(projected,/field\.getValue\(\)\.connect\(method\.getResult\(\)\)/);
 assert.match(projected,/method\.getParameterCount\(\) == 3/);
 assert.doesNotMatch(projected,/getValueType|getModifiers|addVirtualMethods|ScopeListenerDependencies|getClassHierarchy/);
 assert.doesNotMatch(projected,/method\.getVariable\(2\)\.connect\(field\.getValue\(\)\)/);
 assert.ok(projected.includes("private void transformAnnotationProxyMaker(ClassHolder cls) {}"));
});
test("fails closed for changed or repeated patch anchors",()=>{
 assert.throws(()=>repairWeakReferenceDependencies(original.replace("host.add(this);","host.add(other);")),/anchor changed/);
 // The original host.add(this) remains; require the helper to reject double patch explicitly.
 assert.throws(()=>repairWeakReferenceDependencies(repairWeakReferenceDependencies(original)),/already applied/);
});
