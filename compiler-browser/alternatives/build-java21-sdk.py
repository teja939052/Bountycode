#!/usr/bin/env python3
"""Create TeaVM's compile-only archive from the verified Java 21 java.base JMOD.
No class bodies are executed; no handwritten stubs or version rewriting.
Keep this artifact local until JDK redistribution notices are reviewed.
"""
import argparse
import gzip
import hashlib
import json
import pathlib
import struct
import zipfile

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("jdk", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args()
    release = (args.jdk / "release").read_text()
    if 'IMPLEMENTOR_VERSION="Corretto-21.0.12.12.1"' not in release.splitlines():
        raise SystemExit("Expected verified Corretto 21.0.12.12.1")
    jmod = args.jdk / "jmods/java.base.jmod"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    required = {"module-info.class", "java/lang/Object.class", "java/lang/System.class",
                "java/util/Scanner.class", "java/util/PriorityQueue.class", "java/util/List.class"}
    count = 0
    try:
        with zipfile.ZipFile(jmod) as source, temporary.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as out:
            seen = set()
            for entry in sorted(source.infolist(), key=lambda x: x.filename):
                if not entry.filename.startswith("classes/") or not entry.filename.endswith(".class"):
                    continue
                name = entry.filename[len("classes/"):]
                if name in seen or any(part in ("", ".", "..") for part in name.split("/")):
                    raise ValueError("Invalid or duplicate entry: " + name)
                encoded = name.encode("utf-8")
                data = source.read(entry)
                if len(encoded) > 32767 or len(data) > 2147483647 or data[:4] != b"\xca\xfe\xba\xbe" or data[6:8] != b"\x00\x41":
                    raise ValueError("Invalid Java 21 class: " + name)
                out.write(struct.pack(">H", len(encoded)))
                out.write(encoded)
                out.write(struct.pack(">I", len(data)))
                out.write(data)
                seen.add(name)
                count += 1
            if not required.issubset(seen):
                raise ValueError("Missing classes: " + str(required - seen))
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)
    manifest = {"scope": "java.base only", "jdk": "Corretto-21.0.12.12.1", "classes": count,
                "jmodSha256": hashlib.sha256(jmod.read_bytes()).hexdigest(),
                "sdkSha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
                "sdkBytes": args.output.stat().st_size}
    args.output.with_suffix(args.output.suffix + ".json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
