// Run using installed TypeScript, e.g. NODE_PATH=$(npm root -g) node check-jsx.cjs.
// Syntax/transpilation check only; this does not type-check a React application or run a browser.
const fs=require('node:fs'); const path=require('node:path');const ts=require('typescript');
for(const file of ['LearningContentStudio.jsx','CurriculumHub.jsx']){
 const result=ts.transpileModule(fs.readFileSync(path.join(__dirname,file),'utf8'),{fileName:file,reportDiagnostics:true,compilerOptions:{jsx:ts.JsxEmit.ReactJSX,target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}});
 const errors=(result.diagnostics||[]).filter(x=>x.category===ts.DiagnosticCategory.Error);
 if(errors.length){for(const e of errors)console.error(ts.flattenDiagnosticMessageText(e.messageText,'\n'));process.exitCode=1}else console.log(`${file}: JSX transpilation passed`);
}
