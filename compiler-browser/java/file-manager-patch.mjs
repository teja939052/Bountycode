// Bounded experiment: reuse only the standard library file manager.
// Every compilation still creates a new task, source units and output map.
export function patchJavaFileManager(source) {
  function once(before,after) {
    if(source.split(before).length!==2)throw Error("CompilerBridge patch anchor changed");
    source=source.replace(before,after);
  }
  once("    private CompilerBridge() {",
    "    private static StandardJavaFileManager cachedStandard;\n"+
    "    private static final int MAX_STANDARD_USES = 20;\n"+
    "    private static int standardUses;\n"+
    "    private static void discardStandard() {\n"+
    "        StandardJavaFileManager old = cachedStandard;\n"+
    "        cachedStandard = null;\n"+
    "        standardUses = 0;\n"+
    "        if (old != null) try { old.close(); } catch (IOException e) { printMessage(e); }\n"+
    "    }\n\n"+
    "    private CompilerBridge() {");
  once("public static Object[] compile(String[] names, String[] sources, String[] options)",
    "public static synchronized Object[] compile(String[] names, String[] sources, String[] options)");
  once("        StandardJavaFileManager standard = compiler.getStandardFileManager(null, null, null);\n        MemoryFileManager files = new MemoryFileManager(standard);",
    "        // Only the exact browser runner options may share the platform manager.\n"+
    "        boolean reusable = Arrays.equals(options, new String[]{\"-proc:none\", \"-g\"});\n"+
    "        if (!reusable || standardUses >= MAX_STANDARD_USES) discardStandard();\n"+
    "        StandardJavaFileManager standard;\n"+
    "        if (reusable) {\n"+
    "            if (cachedStandard == null) cachedStandard = compiler.getStandardFileManager(null, null, null);\n"+
    "            standard = cachedStandard;\n"+
    "            standardUses++;\n"+
    "        } else {\n"+
    "            standard = compiler.getStandardFileManager(null, null, null);\n"+
    "        }\n"+
    "        MemoryFileManager files = new MemoryFileManager(standard);\n"+
    "        boolean retain = false;");
  once("            return result(successful ? 0 : 1, files.classBytes());",
    "            Object[] output = result(successful ? 0 : 1, files.classBytes());\n"+
    "            retain = reusable && successful;\n"+
    "            return output;");
  once("            try {\n                files.close();\n            } catch (IOException exception) {\n                printMessage(exception);\n            }",
    "            if (reusable) {\n"+
    "                if (!retain) discardStandard();\n"+
    "            } else {\n"+
    "                try { files.close(); } catch (IOException exception) { printMessage(exception); }\n"+
    "            }");
  return source;
}
