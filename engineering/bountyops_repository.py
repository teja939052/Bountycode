"""Read-only commit inspection and local candidate-change artifacts.

Trusted controller selects the repository, pinned commit and exact source-file
allowlist. Candidate input is bounded JSON data, never a Git command or patch
executed on disk. This batch supports replacement of existing regular UTF-8
source files only. No worktree, index, ref, Git object, provider or deployment
writes are performed. Artifacts are not independently tested or authorized.
"""
from dataclasses import asdict, dataclass
import difflib
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import unicodedata

from bountyops_authority import canonical
from bountyops_execution import Limits, _capture, _kill_group, _supported
from bountyops_verifier import parse_json

SHA40 = re.compile(r"[0-9a-f]{40}")
SHA64 = re.compile(r"[0-9a-f]{64}")
SEGMENT = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,79}")
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".css"}
DENIED_DIRS = {"engineering", "tests", "test", "__tests__", "spec", "scripts",
               "infra", "infrastructure", "deploy", "deployment", "migrations",
               "secrets", "credentials", "node_modules", "vendor"}
DENIED_NAMES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1,10)),
                *(f"lpt{i}" for i in range(1,10))}
MAX_DRAFT = 512 * 1024
MAX_LINES = 1200


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _path_allowed(path):
    if type(path) is not str or not 0 < len(path) <= 240:
        return False
    parts = path.split("/")
    if any(not SEGMENT.fullmatch(p) or p.endswith(".") or
           p.split(".")[0].lower() in DENIED_NAMES for p in parts):
        return False
    folded = [p.lower() for p in parts]
    if any(p in DENIED_DIRS for p in folded[:-1]):
        return False
    name = folded[-1]
    stem = name.rsplit(".",1)[0]
    if (Path(name).suffix not in SUFFIXES or stem.startswith(("test_", "spec_", "conftest"))
            or stem.endswith(("_test", "_spec", ".test", ".spec", ".config"))
            or any(x in stem for x in ("secret", "credential", "password", "token", "deploy",
                                      "migration", "release", "auth", "permission", "policy",
                                      "config", "settings", "security"))):
        return False
    return True


def _text(data, max_bytes):
    if type(data) is not bytes or len(data) > max_bytes:
        raise ValueError("File size limit exceeded")
    try:
        text = data.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError("Non-UTF8 file") from exc
    if any(unicodedata.category(ch) in ('Cc','Cf') and ch not in "\n\t" for ch in text):
        raise ValueError("Unsupported control characters or line endings")
    if len(text.splitlines()) > MAX_LINES:
        raise ValueError("File line limit exceeded")
    return text


@dataclass(frozen=True)
class FilePolicy:
    allowed_paths: tuple[str, ...]
    max_changes: int = 4
    max_blob_bytes: int = 32768
    max_replacement_bytes: int = 65536
    max_changed_lines: int = 200

    def __post_init__(self):
        if (type(self.allowed_paths) is not tuple or not 1 <= len(self.allowed_paths) <= 32
                or any(not _path_allowed(p) for p in self.allowed_paths)
                or len({p.casefold() for p in self.allowed_paths}) != len(self.allowed_paths)):
            raise ValueError("Invalid or protected file allowlist")
        for value, upper in ((self.max_changes,16),(self.max_blob_bytes,65536),
                             (self.max_replacement_bytes,262144),(self.max_changed_lines,2400)):
            if type(value) is not int or not 1 <= value <= upper:
                raise ValueError("Invalid file budget")

    @property
    def sha256(self):
        values = asdict(self)
        values["allowed_paths"] = sorted(self.allowed_paths)
        return sha(canonical({"schema":1, **values}))


@dataclass(frozen=True)
class File:
    path: str
    git_blob: str
    content: bytes

    @property
    def sha256(self):
        return sha(self.content)


@dataclass(frozen=True)
class Snapshot:
    commit: str
    policy_sha256: str
    files: tuple[File, ...]

    @property
    def sha256(self):
        return sha(canonical({"schema":1,"commit":self.commit,"policy":self.policy_sha256,
                              "files":[{"path":f.path,"blob":f.git_blob,"sha256":f.sha256}
                                       for f in self.files]}))


@dataclass(frozen=True)
class Candidate:
    manifest: bytes
    diff: str
    changed_files: int
    added_lines: int
    removed_lines: int
    status: str = "CANDIDATE_CREATED"
    release_authorized: bool = False

    @property
    def sha256(self):
        return sha(self.manifest)


class Repository:
    """Trusted repository path; commands are a fixed, read-only Git subset."""
    def __init__(self, path):
        self._path = Path(path).resolve(strict=True)
        executable = shutil.which("git")
        if not self._path.is_dir() or not executable or not _supported():
            raise ValueError("Local Linux Git repository required")
        self._git = str(Path(executable).resolve(strict=True))

    def _read(self, args, *, limit=1024*1024):
        limits = Limits(output_bytes=limit, wall_seconds=5)
        # Local repository configuration and Git installation are trusted.
        # Disable inherited config/credentials, replacement objects, optional
        # locks, prompts and transport, including partial-clone lazy fetch.
        env = {"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","HOME":"/nonexistent",
               "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
               "GIT_NO_REPLACE_OBJECTS":"1","GIT_OPTIONAL_LOCKS":"0",
               "GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":""}
        proc = subprocess.Popen([self._git,"-C",str(self._path),*args], env=env,
                                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                close_fds=True,start_new_session=True,shell=False)
        try:
            status, out, err = _capture(proc,limits,time.monotonic()+limits.wall_seconds)
        finally:
            try:
                _kill_group(proc)
            finally:
                proc.stdout.close()
                proc.stderr.close()
                proc.wait(timeout=2)
        if status is not None or proc.returncode != 0 or err:
            raise ValueError("Read-only Git inspection failed")
        return out

    def inspect(self, commit, policy):
        if type(commit) is not str or not SHA40.fullmatch(commit) or type(policy) is not FilePolicy:
            raise ValueError("Pinned SHA-1 commit and trusted policy required")
        if self._read(["cat-file","-t",commit],limit=64) != b"commit\n":
            raise ValueError("Object is not a commit")
        raw = self._read(["ls-tree","-r","-z","--full-tree",commit])
        entries = {}
        aliases = {}
        prefix_aliases = {}
        for record in raw.split(b"\x00"):
            if not record:
                continue
            metadata,path = record.split(b"\t",1)
            mode, kind, oid = metadata.decode("ascii").split(" ")
            name = path.decode("utf-8","surrogateescape")
            if name in entries or not SHA40.fullmatch(oid):
                raise ValueError("Invalid tree inventory")
            entries[name] = (mode,kind,oid)
            key = unicodedata.normalize("NFKC", name).casefold()
            aliases.setdefault(key, []).append(name)
            parts = name.split("/")
            for i in range(1,len(parts)):
                prefix = "/".join(parts[:i])
                prefix_aliases.setdefault(unicodedata.normalize("NFKC",prefix).casefold(),set()).add(prefix)
        files = []
        for name in sorted(policy.allowed_paths):
            if aliases.get(name.casefold()) != [name]:
                raise ValueError("Missing or ambiguous file")
            parts = name.split("/")
            for i in range(1,len(parts)):
                prefix = "/".join(parts[:i])
                if prefix_aliases.get(prefix.casefold()) != {prefix} or prefix.casefold() in aliases:
                    raise ValueError("Ambiguous directory prefix")
            mode,kind,oid = entries[name]
            if mode != "100644" or kind != "blob":
                raise ValueError("Only existing regular non-executable files allowed")
            size = int(self._read(["cat-file","-s",oid],limit=64))
            if not 0 <= size <= policy.max_blob_bytes:
                raise ValueError("File size limit exceeded")
            content = self._read(["cat-file","blob",oid],limit=max(1,policy.max_blob_bytes))
            # Check exact Git blob identity, not a smudged worktree version.
            if (len(content) != size or
                    hashlib.sha1(b"blob "+str(size).encode()+b"\x00"+content).hexdigest() != oid):
                raise ValueError("Blob identity mismatch")
            _text(content,policy.max_blob_bytes)
            files.append(File(name,oid,content))
        return Snapshot(commit,policy.sha256,tuple(files))

    def create(self, commit, policy, draft):
        return build(self.inspect(commit,policy),policy,draft)

    def replay(self, commit, policy, artifact):
        """Recompute the candidate from pinned Git objects, rejecting tampering."""
        if type(artifact) is not Candidate or type(artifact.manifest) is not bytes:
            raise ValueError("Invalid artifact")
        if len(artifact.manifest) > MAX_DRAFT * 2:
            raise ValueError("Artifact size limit exceeded")
        try:
            manifest = parse_json(artifact.manifest)
            draft = canonical({"schema":1,"changes":[
                {"path":c["path"],"before_sha256":c["before_sha256"],"replacement":c["replacement"]}
                for c in manifest["changes"]]})
            rebuilt = self.create(commit,policy,draft)
            if rebuilt != artifact:
                raise ValueError("Candidate artifact mismatch")
            return rebuilt
        except (KeyError,TypeError,ValueError,UnicodeError,RecursionError,OverflowError) as exc:
            raise ValueError("Candidate artifact mismatch") from exc


def build(snapshot,policy,draft):
    """Pure transformation from trusted snapshot and untrusted replacement data."""
    if (type(snapshot) is not Snapshot or type(policy) is not FilePolicy
            or snapshot.policy_sha256 != policy.sha256
            or tuple(f.path for f in snapshot.files) != tuple(sorted(policy.allowed_paths))
            or type(draft) is not bytes or not 0 < len(draft) <= MAX_DRAFT):
        raise ValueError("Invalid candidate input")
    try:
        raw = parse_json(draft)
        if (type(raw) is not dict or set(raw) != {"schema","changes"}
                or type(raw["schema"]) is not int or raw["schema"] != 1
                or type(raw["changes"]) is not list
                or not 1 <= len(raw["changes"]) <= policy.max_changes):
            raise ValueError("Invalid change inventory")
        files = {f.path:f for f in snapshot.files}
        edits = {}
        for item in raw["changes"]:
            if type(item) is not dict or set(item) != {"path","before_sha256","replacement"}:
                raise ValueError("Invalid change fields")
            name, before, replacement = item["path"],item["before_sha256"],item["replacement"]
            if (not _path_allowed(name) or name not in files or name in edits
                    or type(before) is not str or not SHA64.fullmatch(before)
                    or before != files[name].sha256 or type(replacement) is not str):
                raise ValueError("Unapproved path or stale base digest")
            content = replacement.encode("utf-8")
            _text(content,policy.max_blob_bytes)
            if content == files[name].content:
                raise ValueError("No-op change")
            edits[name] = content
        if sum(map(len,edits.values())) > policy.max_replacement_bytes:
            raise ValueError("Replacement budget exceeded")
        manifest_changes = []
        diffs=[]
        added=removed=0
        for name,content in sorted(edits.items()):
            old=files[name]
            a=_text(old.content,policy.max_blob_bytes).splitlines(keepends=True)
            b=_text(content,policy.max_blob_bytes).splitlines(keepends=True)
            for kind,i,j,k,l in difflib.SequenceMatcher(None,a,b).get_opcodes():
                if kind != "equal":
                    removed += j-i
                    added += l-k
            if added+removed > policy.max_changed_lines:
                raise ValueError("Changed-line budget exceeded")
            # Human review preview only: do not feed this back into git apply.
            for line in difflib.unified_diff(a,b,fromfile="a/"+name,tofile="b/"+name):
                diffs.append(line if line.endswith("\n") else line+"\n\\ No newline at end of file\n")
            manifest_changes.append({"path":name,"before_git_blob":old.git_blob,
                                     "before_sha256":old.sha256,"after_sha256":sha(content),
                                     "replacement":content.decode("utf-8")})
        manifest=canonical({"schema":1,"base_commit":snapshot.commit,"policy_sha256":policy.sha256,
                            "snapshot_sha256":snapshot.sha256,"changes":manifest_changes,
                            "impact":{"files":len(edits),"added_lines":added,"removed_lines":removed}})
        return Candidate(manifest,"".join(diffs),len(edits),added,removed)
    except (TypeError,UnicodeError,RecursionError,OverflowError,KeyError) as exc:
        raise ValueError("Invalid candidate data") from exc
