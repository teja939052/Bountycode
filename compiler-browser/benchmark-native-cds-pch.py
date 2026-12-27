"""Offline feasibility benchmark, NOT a student-code runner or service.
Only built-in trusted source generators are accepted. Never expose as API.
Measures fresh native compile + execution processes, with host filesystem
caches and build-time archives. No network or tenant sandbox cost is measured.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time


def checked(args, cwd, stdin="", expected=0):
    result = subprocess.run(args, cwd=cwd, input=stdin, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=30, env={"PATH": os.defpath, "LANG": "C.UTF-8"})
    if expected == 0:
        assert result.returncode == 0, (args, result.stderr)
    else:
        assert result.returncode != 0, args
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(language, n):
    return {
        "c": '#include <stdio.h>\nint main(void){static int count;int x;'
             f'if(scanf("%d",&x)!=1)return 1;printf("%d/%d\\n",x+{n},++count);return 0;}}',
        "cpp": '#include <iostream>\n#include <vector>\nint main(){static int count;int x;'
               f'if(!(std::cin>>x))return 1;std::vector<int> v{{x,{n}}};'
               'std::cout<<v[0]+v[1]<<"/"<<++count<<std::endl;}',
        "python": 'import builtins\nfrom collections import deque\n'
                  'builtins.count=getattr(builtins,"count",0)+1\n'
                  f'print(str(sum(deque([int(input()),{n}])))+"/"+str(builtins.count))',
        "java": 'import java.util.Scanner; import java.util.ArrayList; public class Main {'
                'static int count; public static void main(String[] args){'
                f'var v=new ArrayList<Integer>();v.add(new Scanner(System.in).nextInt());v.add({n});'
                'System.out.println((v.get(0)+v.get(1))+"/"+ ++count);}}',
    }[language]


with tempfile.TemporaryDirectory(prefix="bountyforge-native-proof-") as name:
    root = Path(name)
    gcc = shutil.which("gcc")
    gxx = shutil.which("g++")
    java = shutil.which("java")
    assert gcc and gxx and java
    jf = [java, "-XX:TieredStopAtLevel=1", "-Xshare:on"]
    jcompiler = ["-m", "jdk.compiler/com.sun.tools.javac.Main",
                 "-source", "21", "-target", "21", "-proc:none", "Main.java"]
    cppflags = ["-std=c++17", "-O0", "-fno-exceptions"]
    version = {"gcc": checked([gcc, "--version"], root).stdout.splitlines()[0],
               "g++": checked([gxx, "--version"], root).stdout.splitlines()[0],
               "java": checked([java, "-version"], root).stderr.strip(),
               "python": sys.version}
    assert 'version "21.' in version["java"]
    includes = checked([gxx, "-E", "-x", "c++", "-v", "-"], root).stderr
    # Find the actual header through the compiler's own search list.
    paths = includes.split("#include <...> search starts here:")[1].split("End of search list.")[0].splitlines()
    header = next(Path(p.strip()) / "iostream" for p in paths if (Path(p.strip()) / "iostream").is_file())
    pch = root / "pch"
    pch.mkdir()
    archive = root / "javac.jsa"
    start = time.perf_counter()
    shutil.copyfile(header, pch / "iostream")
    checked([gxx, *cppflags, "-x", "c++-header", str(pch / "iostream"), "-o", str(pch / "iostream.gch")], root)
    pch_ms = (time.perf_counter() - start) * 1000
    (root / "Main.java").write_text(source("java", 1))
    start = time.perf_counter()
    # This JVM only compiles a trusted fixture; no submitted class is loaded
    # into the archive generation JVM.
    checked([java, "-XX:TieredStopAtLevel=1", f"-XX:ArchiveClassesAtExit={archive}", *jcompiler], root)
    cds_ms = (time.perf_counter() - start) * 1000
    # Prove optimizations are actually in use, rather than inferred.
    (root / "main.cpp").write_text(source("cpp", 1))
    probe = checked([gxx, *cppflags, "-I", str(pch), "-H", "main.cpp", "-o", "program"], root)
    assert any(line.startswith("! ") and "iostream.gch" in line for line in probe.stderr.splitlines()), probe.stderr[:500]
    log = root / "class-load.log"
    checked([*jf, f"-XX:SharedArchiveFile={archive}", f"-Xlog:class+load=info:file={log}", *jcompiler], root)
    shared_compiler = [line for line in log.read_text().splitlines()
                       if "com.sun.tools.javac." in line and "shared objects file (top)" in line]
    assert shared_compiler, "Compiler classes were not loaded from dynamic CDS"
    setup = {"pch_bytes": (pch / "iostream.gch").stat().st_size,
             "pch_sha256": digest(pch / "iostream.gch"), "pch_build_ms": pch_ms,
             "cds_bytes": archive.stat().st_size, "cds_sha256": digest(archive),
             "cds_build_ms": cds_ms, "cds_shared_compiler_classes": len(shared_compiler)}
    print(json.dumps({"versions": version, "setup": setup}), flush=True)
    records = []
    for language in ("c", "cpp", "python", "java"):
        for mode in ("baseline", "optimized"):
            for n in range(1, 16):
                begin = time.perf_counter()
                with tempfile.TemporaryDirectory(dir=root, prefix="fresh-") as work:
                    cwd = Path(work)
                    file = {"c":"main.c","cpp":"main.cpp","python":"main.py","java":"Main.java"}[language]
                    (cwd / file).write_text(source(language, n))
                    if language == "c":
                        checked([gcc, "-std=c17", "-O0", file, "-o", "program"], cwd)
                        run = [str(cwd / "program")]
                    elif language == "cpp":
                        use_pch = ["-I", str(pch)] if mode == "optimized" else []
                        checked([gxx, *cppflags, *use_pch, file, "-o", "program"], cwd)
                        run = [str(cwd / "program")]
                    elif language == "java":
                        use_cds = [f"-XX:SharedArchiveFile={archive}"] if mode == "optimized" else []
                        checked([*jf, *use_cds, *jcompiler], cwd)
                        # Disposable JVM: no application class, static field,
                        # stdin, filesystem or user heap reused across requests.
                        run = [*jf, "-cp", ".", "Main"]
                    else:
                        run = [sys.executable, "-I", "-u", file]
                    compile_ms = (time.perf_counter() - begin) * 1000
                    result = checked(run, cwd, f"{41+n}\n")
                    elapsed = (time.perf_counter() - begin) * 1000
                    assert result.stdout == f"{41+2*n}/1\n", result.stdout
                    assert not result.stderr, result.stderr
                record = {"language": language, "mode": mode, "edit": n,
                          "compile_and_setup_ms": compile_ms, "total_ms": elapsed,
                          "stdout": result.stdout, "source_sha256":hashlib.sha256(source(language,n).encode()).hexdigest()}
                records.append(record)
                print(json.dumps(record), flush=True)
    summary = []
    for language in ("c", "cpp", "python", "java"):
        for mode in ("baseline", "optimized"):
            values = [r["total_ms"] for r in records if r["language"] == language and r["mode"] == mode]
            summary.append({"language": language, "mode": mode, "count": len(values),
                            "first_ms": values[0], "p50_ms": statistics.median(values),
                            "p95_ms": sorted(values)[math.ceil(len(values)*0.95)-1], "max_ms":max(values)})
    # Treat syntax errors as errors, not fallback successes. Each compiler
    # receives malformed source in a fresh directory; no old executable can run.
    negatives = {}
    for language in ("c", "cpp", "python", "java"):
        with tempfile.TemporaryDirectory(dir=root, prefix="invalid-") as work:
            cwd = Path(work)
            file = {"c":"main.c","cpp":"main.cpp","python":"main.py","java":"Main.java"}[language]
            malformed = "def broken(:\n" if language == "python" else (
                'public class Main { static int x = ; }' if language == "java" else
                'int main(){int x = ;}')
            (cwd / file).write_text(malformed)
            command = {"c":[gcc,"-std=c17","-O0",file,"-o","program"],
                       "cpp":[gxx,*cppflags,"-I",str(pch),file,"-o","program"],
                       "python":[sys.executable,"-I",file],
                       "java":[*jf,f"-XX:SharedArchiveFile={archive}",*jcompiler]}[language]
            result = checked(command,cwd,expected=1)
            assert result.stderr and not (cwd/"program").exists() and not (cwd/"Main.class").exists()
            negatives[language] = {"exit_code":result.returncode,"stderr":result.stderr[:500]}
    print(json.dumps({"syntax_errors":negatives}),flush=True)
    print(json.dumps({"scope": "trusted native fixture processes; no tenant sandbox, network, API or empty host cache", "summary": summary}), flush=True)
    if any(r["p95_ms"] >= 1000 for r in summary if r["mode"] == "optimized"):
        raise SystemExit("Optimized native fixture p95 failed 1000 ms gate")
