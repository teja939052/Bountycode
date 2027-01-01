import java.io.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.tools.*;
import com.sun.source.tree.*;
import com.sun.source.util.*;

/** Trusted parse-only helper. Learner source is data on stdin, never launched. */
class JavaSyntaxAst {
    static final int LIMIT=120000, MAX_NODES=20000, MAX_FINDINGS=1024;
    static final Set<Tree.Kind> KINDS=EnumSet.of(
        Tree.Kind.FOR_LOOP, Tree.Kind.ENHANCED_FOR_LOOP, Tree.Kind.WHILE_LOOP,
        Tree.Kind.DO_WHILE_LOOP, Tree.Kind.IF, Tree.Kind.SWITCH, Tree.Kind.SWITCH_EXPRESSION,
        Tree.Kind.METHOD, Tree.Kind.CLASS, Tree.Kind.ARRAY_ACCESS,
        Tree.Kind.NEW_ARRAY, Tree.Kind.LESS_THAN, Tree.Kind.LESS_THAN_EQUAL,
        Tree.Kind.GREATER_THAN, Tree.Kind.GREATER_THAN_EQUAL, Tree.Kind.ASSIGNMENT,
        Tree.Kind.POSTFIX_INCREMENT, Tree.Kind.PREFIX_INCREMENT);
    public static void main(String[] args) throws Exception {
        byte[] bytes=System.in.readNBytes(LIMIT+1);
        if(bytes.length>LIMIT) { System.out.println("LIMIT"); return; }
        JavaCompiler compiler=ToolProvider.getSystemJavaCompiler();
        if(compiler==null) { System.out.println("UNAVAILABLE"); return; }
        String source=new String(bytes,StandardCharsets.UTF_8);
        DiagnosticCollector<JavaFileObject> diagnostics=new DiagnosticCollector<>();
        JavaFileObject file=new SimpleJavaFileObject(URI.create("string:///Main.java"),JavaFileObject.Kind.SOURCE) {
            @Override public CharSequence getCharContent(boolean ignoreEncodingErrors) { return source; }
        };
        try(StandardJavaFileManager manager=compiler.getStandardFileManager(diagnostics,Locale.ROOT,StandardCharsets.UTF_8)) {
            JavacTask task=(JavacTask)compiler.getTask(new StringWriter(),manager,diagnostics,
                List.of("-proc:none","-source","17"),null,List.of(file));
            // Only parse; never analyze, generate, invoke annotation processors or run the program.
            Iterable<? extends CompilationUnitTree> units=task.parse();
            List<String> errors=new ArrayList<>();
            for(var d:diagnostics.getDiagnostics()) {
                if(d.getKind()==Diagnostic.Kind.ERROR && errors.size()<64)
                    errors.add("ERROR\t"+d.getLineNumber()+"\t"+d.getColumnNumber());
            }
            if(!errors.isEmpty()) {
                System.out.println("INVALID");
                errors.forEach(System.out::println);
                return;
            }
            SourcePositions positions=Trees.instance(task).getSourcePositions();
            List<String> findings=new ArrayList<>();
            int[] count={0};
            for(CompilationUnitTree unit:units) {
                new TreeScanner<Void,Void>() {
                    @Override public Void scan(Tree tree,Void ignored) {
                        if(tree==null) return null;
                        if(++count[0]>MAX_NODES) throw new IllegalStateException("node budget");
                        if(KINDS.contains(tree.getKind())) {
                            if(findings.size()>=MAX_FINDINGS) throw new IllegalStateException("finding budget");
                            long pos=positions.getStartPosition(unit,tree);
                            if(pos>=0) findings.add(tree.getKind().name()+"\t"+unit.getLineMap().getLineNumber(pos)
                                +"\t"+unit.getLineMap().getColumnNumber(pos));
                        }
                        return super.scan(tree,ignored);
                    }
                }.scan(unit,null);
            }
            System.out.println("OK");
            findings.forEach(System.out::println);
        } catch(IllegalStateException | StackOverflowError e) {
            System.out.println("LIMIT");
        }
    }
}
