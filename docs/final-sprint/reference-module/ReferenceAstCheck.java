import java.nio.file.*;
import java.util.*;
import javax.tools.*;
import com.sun.source.tree.*;
import com.sun.source.util.*;

/** Test-only genuine Java AST and diagnostic probe for a fixed reference fixture.
 * Never call this on untrusted learner code or use as a production runtime. */
class ReferenceAstCheck {
    public static void main(String[] args) throws Exception {
        Path source = Path.of(args[0]);
        String expected = args[1];
        JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
        if (compiler == null) throw new IllegalStateException("JDK compiler unavailable");
        DiagnosticCollector<JavaFileObject> diagnostics = new DiagnosticCollector<>();
        try (StandardJavaFileManager manager = compiler.getStandardFileManager(diagnostics, Locale.ROOT, null)) {
            JavacTask task = (JavacTask) compiler.getTask(null, manager, diagnostics,
                List.of("-proc:none"), null, manager.getJavaFileObjects(source.toFile()));
            var units = task.parse();
            task.analyze();
            var errors = diagnostics.getDiagnostics().stream().filter(x -> x.getKind() == Diagnostic.Kind.ERROR).toList();
            if (expected.equals("SYNTAX_ERROR")) {
                if (errors.isEmpty() || errors.stream().noneMatch(x -> x.getLineNumber() == 8 && x.getColumnNumber() > 0))
                    throw new AssertionError("Expected genuine line-8 compiler diagnostic, got " + errors);
                for (var error : errors) System.out.printf("diagnostic %s line=%d column=%d code=%s%n",
                    error.getKind(), error.getLineNumber(), error.getColumnNumber(), error.getCode());
                return;
            }
            if (!errors.isEmpty()) throw new AssertionError(errors);
            SourcePositions positions = Trees.instance(task).getSourcePositions();
            String original = Files.readString(source);
            List<String> conditions = new ArrayList<>();
            for (CompilationUnitTree unit : units) {
                new TreeScanner<Void, Void>() {
                    @Override public Void visitForLoop(ForLoopTree node, Void ignored) {
                        var cond = node.getCondition();
                        long start = positions.getStartPosition(unit, cond);
                        long end = positions.getEndPosition(unit, cond);
                        String range = original.substring((int)start, (int)end);
                        conditions.add(range);
                        System.out.printf("AST %s source=%s line=%d column=%d offsets=[%d,%d)%n",
                            cond.getKind(), range, unit.getLineMap().getLineNumber(start),
                            unit.getLineMap().getColumnNumber(start), start, end);
                        if (range.equals(expected)) {
                            Tree.Kind want = expected.contains("<=") ? Tree.Kind.LESS_THAN_EQUAL : Tree.Kind.LESS_THAN;
                            if (cond.getKind() != want || unit.getLineMap().getLineNumber(start) != 6)
                                throw new AssertionError("Wrong AST or source line");
                        }
                        return super.visitForLoop(node, ignored);
                    }
                }.scan(unit, null);
            }
            if (!conditions.equals(List.of("i < rows", expected))) throw new AssertionError(conditions);
        }
    }
}
