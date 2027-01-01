import { useEffect, useRef, type ReactNode } from "react";
import "./lessonNotebook.css";

type Chapter = { step_id?: string; title: string };
type Props = {
  domain: string;
  chapters: Chapter[];
  current: number;
  busy: boolean;
  onRevisit: (index: number) => void;
  children: ReactNode;
};

/** Reading navigation only. The lesson player owns progression and submissions. */
export default function LessonNotebook({ domain, chapters, current, busy, onRevisit, children }: Props) {
  const page = useRef<HTMLDivElement>(null);
  const previous = useRef(current);
  useEffect(() => {
    if (previous.current !== current) {
      page.current?.focus({ preventScroll: true });
      previous.current = current;
    }
  }, [current]);

  return <div className="lesson-notebook" data-domain={domain.toLowerCase()}>
    <div className="lesson-notebook-layout">
      <nav className="lesson-notebook-rail" aria-label="Lesson chapters">
        <p>In this lesson</p>
        <ol>{chapters.map((chapter, index) => <li key={chapter.step_id ?? index}>
          <button type="button" aria-current={index === current ? "step" : undefined}
            disabled={busy || index > current}
            onClick={() => { if (!busy && index < current) onRevisit(index); }}>
            <span aria-hidden="true">{index + 1}</span>
            <span>{chapter.title}</span>
          </button>
        </li>)}</ol>
      </nav>
      <div ref={page} tabIndex={-1} className="lesson-notebook-page">{children}</div>
    </div>
  </div>;
}
