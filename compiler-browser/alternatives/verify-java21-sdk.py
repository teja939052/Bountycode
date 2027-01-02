#!/usr/bin/env python3
"""Independently compare each SDK entry to the pinned JDK's java.base JMOD."""
import gzip
import hashlib
import pathlib
import struct
import sys
import zipfile


def verify(jmod, sdk, expected):
    if hashlib.sha256(sdk.read_bytes()).hexdigest() != expected:
        raise ValueError("SDK digest does not match the previously observed digest")
    with zipfile.ZipFile(jmod) as source:
        entries = {e.filename[8:]: e for e in source.infolist() if e.filename.startswith("classes/") and e.filename.endswith(".class")}
        if len(entries) != len([e for e in source.infolist() if e.filename.startswith("classes/") and e.filename.endswith(".class")]):
            raise ValueError("Duplicate JMOD class")
        seen = set()
        with gzip.open(sdk, "rb") as stream:
            while True:
                header = stream.read(2)
                if not header:
                    break
                if len(header) != 2:
                    raise ValueError("Truncated name length")
                length = struct.unpack(">H", header)[0]
                name = stream.read(length).decode("utf-8")
                size = stream.read(4)
                if len(size) != 4 or name in seen or name not in entries:
                    raise ValueError("Invalid, duplicate or unexpected class")
                expected_bytes = source.read(entries[name])
                if struct.unpack(">I", size)[0] != len(expected_bytes) or stream.read(len(expected_bytes)) != expected_bytes:
                    raise ValueError("Class mismatch: " + name)
                seen.add(name)
        if seen != set(entries) or not {"java/lang/Object.class", "java/util/Scanner.class"} <= seen:
            raise ValueError("Incomplete SDK")
    return len(seen)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: verify-java21-sdk.py JAVA_BASE_JMOD SDK EXPECTED_SHA256")
    print("Independently matched JMOD classes:", verify(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]))
