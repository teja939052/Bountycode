import gzip
import hashlib
import importlib.util
import pathlib
import struct
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location("verify_sdk", pathlib.Path(__file__).with_name("verify-java21-sdk.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SdkVerificationTests(unittest.TestCase):
    def test_exact_content_and_mutations(self):
        classes = {"java/lang/Object.class": b"object", "java/util/Scanner.class": b"scanner"}
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            jmod, sdk = root / "test.jmod", root / "test.bin"
            with zipfile.ZipFile(jmod, "w") as archive:
                for name, value in classes.items():
                    archive.writestr("classes/" + name, value)

            def write(entries):
                with gzip.open(sdk, "wb") as out:
                    for name, value in entries:
                        encoded = name.encode()
                        out.write(struct.pack(">H", len(encoded)) + encoded + struct.pack(">I", len(value)) + value)
                return hashlib.sha256(sdk.read_bytes()).hexdigest()

            digest = write(classes.items())
            self.assertEqual(module.verify(jmod, sdk, digest), 2)
            with self.assertRaises(ValueError):
                module.verify(jmod, sdk, "0" * 64)
            digest = write([(name, b"wrong" if name.endswith("Object.class") else value) for name, value in classes.items()])
            with self.assertRaises(ValueError):
                module.verify(jmod, sdk, digest)
            digest = write(list(classes.items())[:1])
            with self.assertRaises(ValueError):
                module.verify(jmod, sdk, digest)


if __name__ == "__main__":
    unittest.main()
