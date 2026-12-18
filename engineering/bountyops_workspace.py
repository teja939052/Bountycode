"""Disposable, private candidate workspace for selected committed source files.

Materializes only the trusted FilePolicy inventory, not an entire checkout.
No .git, dependencies, hooks, credentials from environment, or execution.
The controller holds the expected receipt in memory and checks exact inventory,
hashes, permissions and file types before use and before cleanup. This is not
an OS sandbox, a concurrent-writer-proof snapshot, or a crash-recovery service.
Only trusted callers may access the directory; do not run candidate code here.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import secrets
import shutil
import stat

from bountyops_authority import canonical
from bountyops_repository import Candidate, FilePolicy, Repository, sha
from bountyops_verifier import parse_json


class WorkspaceError(RuntimeError):
    pass


@dataclass(frozen=True)
class FileReceipt:
    path: str
    size: int
    sha256: str


@dataclass(frozen=True)
class Receipt:
    commit: str
    candidate_sha256: str
    snapshot_sha256: str
    files: tuple[FileReceipt, ...]

    @property
    def sha256(self):
        return sha(canonical({"schema":1,"commit":self.commit,"candidate":self.candidate_sha256,
                              "snapshot":self.snapshot_sha256,
                              "files":[{"path":f.path,"size":f.size,"sha256":f.sha256}
                                       for f in self.files]}))


@dataclass(frozen=True)
class Check:
    status: str
    receipt_sha256: str
    release_authorized: bool = False


DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def _identity(info):
    return (info.st_dev,info.st_ino)


def _private_dir(info):
    return (stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode)==0o700
            and info.st_uid==os.getuid())


def _private_file(info):
    return (stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o600
            and info.st_uid==os.getuid() and info.st_nlink==1)


def _fingerprint(info):
    return (_identity(info),info.st_mode,info.st_uid,info.st_nlink,info.st_size,
            info.st_mtime_ns,info.st_ctime_ns)


def _write_file(root_fd,path,data):
    parts=path.split("/")
    current=os.dup(root_fd)
    try:
        for part in parts[:-1]:
            try:
                os.mkdir(part,0o700,dir_fd=current)
            except FileExistsError:
                pass
            child=os.open(part,DIR_FLAGS,dir_fd=current)
            os.close(current)
            current=child
            os.fchmod(current,0o700)
            if not _private_dir(os.fstat(current)):
                raise WorkspaceError("Unexpected materialization directory")
        fd=os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,
                   0o600,dir_fd=current)
        try:
            os.fchmod(fd,0o600)
            remaining=memoryview(data)
            while remaining:
                written=os.write(fd,remaining)
                if written<=0:
                    raise WorkspaceError("Incomplete file write")
                remaining=remaining[written:]
        finally:
            os.close(fd)
    finally:
        os.close(current)


def _read_file(directory,name,expected):
    fd=os.open(name,FILE_FLAGS,dir_fd=directory)
    try:
        before=os.fstat(fd)
        if not _private_file(before) or before.st_size!=expected.size:
            raise WorkspaceError("Unexpected file metadata")
        content=bytearray()
        while len(content)<=expected.size:
            chunk=os.read(fd,min(65536,expected.size-len(content)+1))
            if not chunk:
                break
            content.extend(chunk)
        after=os.fstat(fd)
        linked=os.stat(name,dir_fd=directory,follow_symlinks=False)
        if (_fingerprint(before)!=_fingerprint(after) or _fingerprint(after)!=_fingerprint(linked)
                or len(content)!=expected.size or sha(bytes(content))!=expected.sha256):
            raise WorkspaceError("File integrity mismatch")
        return bytes(content)
    finally:
        os.close(fd)


def _inventory(receipt):
    root={}
    for item in receipt.files:
        current=root
        parts=item.path.split("/")
        for part in parts[:-1]:
            current=current.setdefault(part,{})
        current[parts[-1]]=item
    return root


def _scan(directory,expected):
    before=os.fstat(directory)
    if not _private_dir(before):
        raise WorkspaceError("Unexpected directory metadata")
    seen=set()
    with os.scandir(directory) as entries:
        for entry in entries:
            name=entry.name
            if name not in expected or name in seen:
                raise WorkspaceError("Unexpected workspace entry")
            seen.add(name)
            item=expected[name]
            if type(item) is dict:
                fd=os.open(name,DIR_FLAGS,dir_fd=directory)
                try:
                    _scan(fd,item)
                    linked=os.stat(name,dir_fd=directory,follow_symlinks=False)
                    if _fingerprint(os.fstat(fd))!=_fingerprint(linked):
                        raise WorkspaceError("Directory identity changed")
                finally:
                    os.close(fd)
            else:
                # Reject FIFOs, devices, symlinks and hardlinks before opening.
                if not _private_file(entry.stat(follow_symlinks=False)):
                    raise WorkspaceError("Unexpected file type")
                _read_file(directory,name,item)
    if seen!=set(expected) or _fingerprint(before)!=_fingerprint(os.fstat(directory)):
        raise WorkspaceError("Workspace inventory changed")


class CandidateWorkspace:
    """Single-use context manager, with a private controller-owned parent."""
    def __init__(self, repository, commit, policy, artifact, parent):
        if type(repository) is not Repository or type(policy) is not FilePolicy or type(artifact) is not Candidate:
            raise ValueError("Invalid trusted workspace configuration")
        self._repository=repository
        self._commit=commit
        self._policy=policy
        self._artifact=artifact
        self._parent=Path(parent).absolute()
        self._parent_fd=None
        self._root_fd=None
        self._name=None
        self._receipt=None
        self._used=False
        self._closed=False
        self.last_check=None

    @property
    def path(self):
        if self._root_fd is None or self._closed:
            raise WorkspaceError("Workspace is not active")
        return self._parent/self._name

    @property
    def receipt(self):
        if self._receipt is None:
            raise WorkspaceError("Workspace receipt unavailable")
        return self._receipt

    def _linked(self):
        if self._root_fd is None or self._parent_fd is None:
            return False
        try:
            parent=os.stat(self._parent,follow_symlinks=False)
            linked=os.stat(self._name,dir_fd=self._parent_fd,follow_symlinks=False)
            return (_private_dir(parent) and _identity(parent)==_identity(os.fstat(self._parent_fd))
                    and _identity(linked)==_identity(os.fstat(self._root_fd))
                    and stat.S_ISDIR(linked.st_mode))
        except OSError:
            return False

    def verify(self):
        if self._root_fd is None or self._closed:
            raise WorkspaceError("Workspace is not active")
        try:
            if not self._linked():
                raise WorkspaceError("Workspace identity changed")
            _scan(self._root_fd,_inventory(self.receipt))
            if not self._linked():
                raise WorkspaceError("Workspace identity changed")
            result=Check("WORKSPACE_INTACT",self.receipt.sha256)
        except (OSError,WorkspaceError):
            result=Check("REVIEW_REQUIRED",self.receipt.sha256)
        self.last_check=result
        return result

    def read_verified(self, path):
        """Return one receipt-bound file without following workspace links."""
        if self._root_fd is None or self._closed or type(path) is not str:
            raise WorkspaceError("Workspace is not active")
        expected = next((item for item in self.receipt.files if item.path == path), None)
        if expected is None or self.verify().status != "WORKSPACE_INTACT":
            raise WorkspaceError("File is not in the verified receipt")
        current = os.dup(self._root_fd)
        try:
            parts = path.split("/")
            for part in parts[:-1]:
                child = os.open(part, DIR_FLAGS, dir_fd=current)
                os.close(current)
                current = child
            content = _read_file(current, parts[-1], expected)
        finally:
            os.close(current)
        if self.verify().status != "WORKSPACE_INTACT":
            raise WorkspaceError("Workspace changed while reading")
        return content

    def _cleanup(self):
        # Never remove a replacement at the original pathname. A renamed
        # workspace requires operator recovery, not a search-and-delete.
        try:
            if self._root_fd is not None:
                if not self._linked():
                    raise WorkspaceError("Workspace identity changed; manual cleanup required")
                if not shutil.rmtree.avoids_symlink_attacks:
                    raise WorkspaceError("Safe recursive cleanup unavailable")
                shutil.rmtree(self._name,dir_fd=self._parent_fd)
            elif self._name is not None:
                # A mkdir succeeded but opening it did not. Only remove an
                # empty directory; never recursively delete an unknown object.
                os.rmdir(self._name,dir_fd=self._parent_fd)
        finally:
            if self._root_fd is not None:
                os.close(self._root_fd)
                self._root_fd=None
            if self._parent_fd is not None:
                os.close(self._parent_fd)
                self._parent_fd=None
            self._closed=True

    def _check_location(self):
        # A private workspace must not create even untracked files inside the
        # source checkout or Git's shared/admin directories.
        parent=self._parent.resolve(strict=True)
        repo=self._repository
        forbidden=[repo._path]
        if repo._read(["rev-parse","--is-bare-repository"],limit=64)==b"false\n":
            forbidden.append(Path(os.fsdecode(repo._read(["rev-parse","--show-toplevel"],limit=4096).rstrip(b"\n"))).resolve())
        for args in (["rev-parse","--absolute-git-dir"],["rev-parse","--path-format=absolute","--git-common-dir"]):
            forbidden.append(Path(os.fsdecode(repo._read(args,limit=4096).rstrip(b"\n"))).resolve())
        if any(parent==path or parent.is_relative_to(path) for path in forbidden):
            raise WorkspaceError("Workspace parent overlaps source repository")

    def __enter__(self):
        if self._used:
            raise WorkspaceError("Workspace cannot be reused")
        self._used=True
        self._check_location()
        # Rebuild against Git before any directory is created.
        artifact=self._repository.replay(self._commit,self._policy,self._artifact)
        snapshot=self._repository.inspect(self._commit,self._policy)
        record=parse_json(artifact.manifest)
        if record["snapshot_sha256"]!=snapshot.sha256:
            raise WorkspaceError("Snapshot changed")
        files={f.path:f.content for f in snapshot.files}
        for edit in record["changes"]:
            content=edit["replacement"].encode("utf-8")
            if sha(content)!=edit["after_sha256"]:
                raise WorkspaceError("Candidate digest mismatch")
            files[edit["path"]]=content
        self._receipt=Receipt(self._commit,artifact.sha256,snapshot.sha256,tuple(
            FileReceipt(path,len(data),sha(data)) for path,data in sorted(files.items())))
        try:
            self._parent_fd=os.open(self._parent,DIR_FLAGS)
            if not _private_dir(os.fstat(self._parent_fd)):
                raise WorkspaceError("Workspace parent must be private and controller-owned")
            name="candidate-"+secrets.token_hex(16)
            os.mkdir(name,0o700,dir_fd=self._parent_fd)
            self._name=name
            self._root_fd=os.open(name,DIR_FLAGS,dir_fd=self._parent_fd)
            os.fchmod(self._root_fd,0o700)
            for path,data in sorted(files.items()):
                _write_file(self._root_fd,path,data)
            if self.verify().status!="WORKSPACE_INTACT":
                raise WorkspaceError("Initial workspace verification failed")
            return self
        except BaseException as exc:
            try:
                self._cleanup()
            except Exception as cleanup:
                exc.add_note(f"Workspace cleanup failed: {type(cleanup).__name__}")
            raise

    def close(self):
        if self._closed:
            raise WorkspaceError("Workspace already closed")
        try:
            check=self.verify()
        finally:
            self._cleanup()
        if check.status!="WORKSPACE_INTACT":
            raise WorkspaceError("Workspace integrity failed; candidate discarded")
        return check

    def __exit__(self,kind,exc,traceback):
        if self._closed:
            return False
        try:
            self.close()
        except Exception as cleanup:
            if exc is None:
                raise
            exc.add_note(f"Workspace closure failed: {cleanup}")
        return False
