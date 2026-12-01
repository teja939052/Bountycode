import { forwardRef, type SVGProps } from "react";
import { motion } from "framer-motion";

/**
 * CommitNode - Graphical primitive for a single commit in a Git graph.
 *
 * Renders a commit node with:
 * - Short hash (7 chars)
 * - Commit message
 * - Parent link lines (drawn by parent via connector props)
 * - Optional branch label (badge)
 *
 * This is a presentational primitive only. It does not manage git state,
 * sessions, or scoring. The parent widget (GitLab) owns the graph data
 * and draws connector lines between nodes.
 */
export interface CommitNodeProps {
  /** Short commit hash (7 hex chars) */
  hash: string;
  /** Full commit hash (optional, for tooltip) */
  fullHash?: string;
  /** Commit message */
  message: string;
  /** Author name */
  author?: string;
  /** Commit timestamp (ISO string) */
  timestamp?: string;
  /** Branch labels to display on this commit */
  branches?: string[];
  /** Whether this is the current HEAD commit */
  head?: boolean;
  /** X position of a parent node (for connector line) */
  parentX?: number;
  /** Y position of a parent node (for connector line) */
  parentY?: number;
  /** Whether this node is selected/active */
  active?: boolean;
  /** Callback when the node is clicked */
  onClick?: (hash: string) => void;
  className?: string;
}

const COMMIT_NODE_SIZE = 150;
const NODE_RADIUS = 14;

const CommitNode = forwardRef<HTMLDivElement, CommitNodeProps>(
  (
    {
      hash,
      fullHash,
      message,
      author,
      timestamp,
      branches = [],
      head = false,
      parentX,
      parentY,
      active = false,
      onClick,
      className = "",
      ...props
    },
    ref,
  ) => {
    const shortHash = hash.length > 7 ? hash.slice(0, 7) : hash;
    const truncatedMessage =
      message.length > 40 ? `${message.slice(0, 40)}…` : message;

    return (
      <motion.div
        ref={ref}
        data-testid="commit-node"
        data-hash={shortHash}
        className={[
          "relative flex flex-col items-center gap-1 cursor-pointer transition-all duration-200",
          active
            ? "ring-2 ring-primary ring-offset-1 ring-offset-surface"
            : "",
          className,
        ]
          .join(" ")
          .trim()}
        style={{ width: COMMIT_NODE_SIZE }}
        onClick={() => onClick?.(hash)}
        {...props}
      >
        {/* Optional connector line from parent (drawn by parent positioning) */}
        {parentX != null && parentY != null && (
          <svg
            className="absolute top-0 left-0 w-full h-full pointer-events-none"
            width={COMMIT_NODE_SIZE}
            height={COMMIT_NODE_SIZE}
          >
            <defs>
              <marker
                id="commit-arrow"
                markerWidth="8"
                markerHeight="8"
                refX="6"
                refY="4"
                orient="auto-start-reverse"
              >
                <path d="M0,0 L0,8 L8,4 Z" fill="currentColor" />
              </marker>
            </defs>
            <line
              x1={parentX + NODE_RADIUS}
              y1={parentY}
              x2={COMMIT_NODE_SIZE / 2 - NODE_RADIUS}
              y2={COMMIT_NODE_SIZE / 2}
              stroke="currentColor"
              strokeWidth="2"
              strokeDasharray="6 4"
              marker-end="url(#commit-arrow)"
            />
          </svg>
        )}

        {/* Commit hash badge */}
        <div className="flex items-center gap-1">
          <span
            className="text-[10px] font-mono font-bold text-primary bg-primary/10 px-2 py-0.5 rounded border border-primary/20"
            title={fullHash || hash}
          >
            {shortHash}
          </span>
          {head && (
            <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50/20 px-2 py-0.5 rounded border border-emerald-200">
              HEAD
            </span>
          )}
        </div>

        {/* Branch labels */}
        {branches.length > 0 && (
          <div className="flex gap-1">
            {branches.map((branch, i) => (
              <span
                key={i}
                className="text-[9px] font-bold uppercase tracking-wider text-text-muted bg-surface-2 px-1.5 py-0.5 rounded border border-border/50"
              >
                {branch}
              </span>
            ))}
          </div>
        )}

        {/* Commit message */}
        <div
          className="text-[11px] font-medium text-text-primary text-center leading-snug px-1"
          title={message}
        >
          {truncatedMessage}
        </div>

        {/* Author + timestamp meta */}
        <div className="flex items-center justify-center gap-2 px-1">
          {author && (
            <span className="text-[9px] text-text-muted font-mono" title={author}>
              {author}
            </span>
          )}
          {timestamp && (
            <span className="text-[9px] text-text-muted" title={timestamp}>
              {new Date(timestamp).toLocaleDateString(undefined, {
                month: "short",
                day: "numeric",
              })}
            </span>
          )}
        </div>
      </motion.div>
    );
  },
);

CommitNode.displayName = "CommitNode";
export default CommitNode;

export type { CommitNodeProps };
