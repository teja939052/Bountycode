import { useCallback, useMemo, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import { CommitNode } from "@/components/visual-primitives/CommitNode";

/**
 * GitLab - Configurable Git laboratory.
 *
 * Students manipulate a commit graph: create commits, create branches,
 * merge branches, and reset history. The graph is rendered semantically
 * using CommitNode primitives arranged vertically with connector lines
 * between parent and child commits.
 *
 * Supports actions: create_commit, create_branch, merge, reset.
 *
 * This widget consumes a parent session (sessionId, sessionStudentId) when
 * provided; it never creates an independent widget session.
 */
export interface GitLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

interface Commit {
  id: string;
  shortHash: string;
  message: string;
  author: string;
  timestamp: string;
  parents: string[]; // commit ids
  branches: string[]; // branch names pointing to this commit
}

interface Branch {
  name: string;
  commitId: string;
}

const DEFAULT_COMMITS: Commit[] = [
  {
    id: "c1",
    shortHash: "a1b2c3d",
    message: "Initial project setup",
    author: "Alice",
    timestamp: "2026-01-10T09:00:00Z",
    parents: [],
    branches: ["main"],
  },
  {
    id: "c2",
    shortHash: "e4f5g6h",
    message: "Add user registration",
    author: "Bob",
    timestamp: "2026-01-11T14:30:00Z",
    parents: ["c1"],
    branches: ["main"],
  },
  {
    id: "c3",
    shortHash: "i7j8k9l",
    message: "Add login validation",
    author: "Alice",
    timestamp: "2026-01-12T11:15:00Z",
    parents: ["c2"],
    branches: ["main"],
  },
];

const DEFAULT_BRANCHES: Branch[] = [
  { name: "main", commitId: "c3" },
];

const NODE_SPACING_Y = 170;
const NODE_OFFSET_Y = 40;
const NODE_X = 150;

const GitLab = ({
  skillId = "software_engineering.git_version_control",
  sessionId = null,
  sessionStudentId = null,
  parameters,
  onAction,
  className = "",
}: GitLabProps) => {
  const initialCommits = useMemo<Commit[]>(() => {
    if (Array.isArray(parameters?.commits)) {
      return (parameters.commits as unknown[]).map((c: any) => ({
        id: c.id || `c_${Date.now()}`,
        shortHash: c.short_hash || String(c.id || "abcdefg").slice(0, 7),
        message: c.message || "Commit",
        author: c.author || "Student",
        timestamp: c.timestamp || new Date().toISOString(),
        parents: Array.isArray(c.parents) ? c.parents : [],
        branches: Array.isArray(c.branches) ? c.branches : [],
      }));
    }
    return DEFAULT_COMMITS;
  }, [parameters?.commits]);

  const initialBranches = useMemo<Branch[]>(() => {
    if (Array.isArray(parameters?.branches)) {
      const lastCommit = initialCommits[initialCommits.length - 1];
      return (parameters.branches as unknown[]).map((b: any) => ({
        name: b.name || "main",
        commitId: b.commit_id || lastCommit?.id || "",
      }));
    }
    return DEFAULT_BRANCHES;
  }, [parameters?.branches, initialCommits]);

  const [commits, setCommits] = useState<Commit[]>(initialCommits);
  const [branches, setBranches] = useState<Branch[]>(initialBranches);
  const [headBranch, setHeadBranch] = useState<string>("main");
  const [commitMessage, setCommitMessage] = useState("");
  const [newBranchName, setNewBranchName] = useState("");
  const [mergeTarget, setMergeTarget] = useState<string>(headBranch);
  const [error, setError] = useState<string | null>(null);
  const [actionInProgress, setActionInProgress] = useState(false);

  const headCommitId = useMemo(() => {
    const b = branches.find((br) => br.name === headBranch);
    return b?.commitId;
  }, [branches, headBranch]);

  const headCommit = useMemo(() => commits.find((c) => c.id === headCommitId), [
    commits,
    headCommitId,
  ]);

  const commitCount = useMemo(() => commits.length, [commits]);

  const generateHash = useCallback(() => {
    return Math.random().toString(36).slice(2, 9);
  }, []);

  const handleCreateCommit = useCallback(() => {
    if (!commitMessage.trim()) {
      setError("Commit message is required");
      return;
    }
    setError(null);
    setActionInProgress(true);

    const newId = `c_${Date.now()}`;
    const newCommit: Commit = {
      id: newId,
      shortHash: generateHash(),
      message: commitMessage.trim(),
      author: "Student",
      timestamp: new Date().toISOString(),
      parents: headCommitId ? [headCommitId] : [],
      branches: [headBranch],
    };

    setCommits((prev) => [...prev, newCommit]);
    setBranches((prev) =>
      prev.map((br) =>
        br.name === headBranch ? { ...br, commitId: newId } : br,
      ),
    );
    setCommitMessage("");
    setActionInProgress(false);

    onAction?.("create_commit", {
      commit_id: newId,
      short_hash: newCommit.shortHash,
      message: newCommit.message,
      branch: headBranch,
      parents: newCommit.parents,
    });
  }, [commitMessage, headBranch, headCommitId, generateHash, onAction]);

  const handleCreateBranch = useCallback(() => {
    const name = newBranchName.trim();
    if (!name) {
      setError("Branch name is required");
      return;
    }
    if (branches.some((b) => b.name === name)) {
      setError(`Branch '${name}' already exists`);
      return;
    }
    setError(null);

    const targetCommitId = headCommitId ?? commits[commits.length - 1]?.id ?? "";
    const newBranch: Branch = { name, commitId: targetCommitId };
    setBranches((prev) => [...prev, newBranch]);
    setNewBranchName("");

    onAction?.("create_branch", {
      branch: name,
      commit_id: newBranch.commitId,
      from_branch: headBranch,
    });
  }, [newBranchName, branches, headBranch, headCommitId, commits, onAction]);

  const handleMerge = useCallback(() => {
    if (mergeTarget === headBranch) {
      setError("Cannot merge a branch into itself");
      return;
    }
    const sourceBranch = branches.find((b) => b.name === headBranch);
    const targetBranch = branches.find((b) => b.name === mergeTarget);
    if (!sourceBranch || !targetBranch) {
      setError("Source or target branch not found");
      return;
    }
    setError(null);
    setActionInProgress(true);

    const mergeId = `merge_${Date.now()}`;
    const mergeCommit: Commit = {
      id: mergeId,
      shortHash: generateHash(),
      message: `Merge branch '${headBranch}' into '${mergeTarget}'`,
      author: "Student",
      timestamp: new Date().toISOString(),
      parents: [targetBranch.commitId, sourceBranch.commitId],
      branches: [mergeTarget],
    };

    setCommits((prev) => [...prev, mergeCommit]);
    setBranches((prev) =>
      prev.map((br) =>
        br.name === mergeTarget ? { ...br, commitId: mergeId } : br,
      ),
    );
    setActionInProgress(false);

    onAction?.("merge", {
      merge_commit_id: mergeId,
      source_branch: headBranch,
      target_branch: mergeTarget,
      parents: mergeCommit.parents,
    });
  }, [headBranch, mergeTarget, branches, generateHash, onAction]);

  const handleReset = useCallback(() => {
    setCommits(initialCommits);
    setBranches(initialBranches);
    setHeadBranch("main");
    setMergeTarget("main");
    setCommitMessage("");
    setNewBranchName("");
    setError(null);

    onAction?.("reset", {
      commits: initialCommits,
      branches: initialBranches,
    });
  }, [initialCommits, initialBranches, onAction]);

  const handleSwitchBranch = useCallback((name: string) => {
    setHeadBranch(name);
    setMergeTarget(name);
    onAction?.("switch_branch", { branch: name });
  }, [onAction]);

  const commitIndexById = useMemo(() => {
    const map = new Map<string, number>();
    commits.forEach((c, i) => map.set(c.id, i));
    return map;
  }, [commits]);

  return (
    <Card
      tone="coding"
      interactive
      className={["max-w-4xl mx-auto", className].filter(Boolean).join(" ")}
    >
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Git Laboratory</h3>
            <p className="text-xs text-text-muted">
              Create commits, branches, and merges. Visualize history semantically.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Commits: {commitCount}
            </span>
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded border ${
                headBranch === "main"
                  ? "text-emerald-600 bg-emerald-50 border-emerald-200"
                  : "text-blue-600 bg-blue-50 border-blue-200"
              }`}
            >
              {headBranch}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6">
        <div className="mb-6">
          <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
            Commit History
          </p>
          <div className="relative min-h-[200px]">
            {/* Vertical trunk line */}
            <div className="absolute left-[calc(50%-1px)] top-0 bottom-0 w-px bg-border/40" />

            {commits.map((commit, index) => {
              const isHead = commit.id === headCommitId;
              const parent = commits.find((c) => c.id === commit.parents[0]);
              const parentIndex = parent ? commitIndexById.get(parent.id) : undefined;

              return (
                <div
                  key={commit.id}
                  className="absolute left-1/2 -translate-x-1/2"
                  style={{ top: index * NODE_SPACING_Y }}
                >
                  {parentIndex != null && parentIndex < index && (
                    <svg
                      className="absolute top-full left-[calc(50%-1px)] w-px pointer-events-none"
                      width="2"
                      height={NODE_SPACING_Y - 16}
                    >
                      <line
                        x1="1"
                        y1="0"
                        x2="1"
                        y2={NODE_SPACING_Y - 16}
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeDasharray="6 4"
                      />
                    </svg>
                  )}
                  <CommitNode
                    hash={commit.shortHash}
                    fullHash={commit.id}
                    message={commit.message}
                    author={commit.author}
                    timestamp={commit.timestamp}
                    branches={commit.branches}
                    head={isHead}
                    active={isHead}
                    parentX={NODE_X / 2}
                    parentY={parentIndex != null ? parentIndex * NODE_SPACING_Y + NODE_OFFSET_Y : 0}
                    onClick={() => {}}
                  />
                </div>
              );
            })}
          </div>
        </div>

        {/* Actions panel */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
          <div className="flex flex-col gap-2">
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Commit message
            </label>
            <input
              className="px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
              value={commitMessage}
              onChange={(e) => setCommitMessage(e.target.value)}
              placeholder="e.g. Add navigation component"
            />
            <Button
              variant="primary"
              size="sm"
              onClick={handleCreateCommit}
              disabled={!commitMessage.trim() || actionInProgress}
              loading={actionInProgress}
              fullWidth
            >
              Create Commit
            </Button>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              New branch name
            </label>
            <input
              className="px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
              value={newBranchName}
              onChange={(e) => setNewBranchName(e.target.value)}
              placeholder="e.g. feature/login"
            />
            <Button
              variant="outline"
              size="sm"
              onClick={handleCreateBranch}
              disabled={!newBranchName.trim() || actionInProgress}
              loading={actionInProgress}
              fullWidth
            >
              Create Branch
            </Button>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider">
              Merge target
            </label>
            <select
              className="px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
              value={mergeTarget}
              onChange={(e) => setMergeTarget(e.target.value)}
              disabled={actionInProgress}
            >
              {branches.map((b) => (
                <option key={b.name} value={b.name}>
                  {b.name}
                </option>
              ))}
            </select>
            <Button
              variant="outline"
              size="sm"
              onClick={handleMerge}
              disabled={mergeTarget === headBranch || actionInProgress}
              loading={actionInProgress}
              fullWidth
            >
              Merge
            </Button>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-2">
              Switch branch
            </label>
            <div className="flex gap-2 flex-wrap">
              {branches.map((b) => (
                <Button
                  key={b.name}
                  variant={headBranch === b.name ? "primary" : "outline"}
                  size="sm"
                  onClick={() => handleSwitchBranch(b.name)}
                  disabled={headBranch === b.name}
                >
                  {b.name}
                </Button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-2">
          <Button variant="ghost" size="sm" onClick={handleReset}>
            Reset History
          </Button>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}
      </div>
    </Card>
  );
};

export default GitLab;
