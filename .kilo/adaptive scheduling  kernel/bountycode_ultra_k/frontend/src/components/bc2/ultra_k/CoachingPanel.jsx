import React from 'react';
import './coaching.css';
// Host supplies authorized server projection; no client-side progression decisions.
export default function CoachingPanel({advice, onPractice}) {
  if (!advice || advice.scope !== 'optional_coaching') return null;
  const labels={discover:'Explore the idea',repair:'Revisit a tricky idea',scaffold:'Try a smaller example',transfer:'Try something unfamiliar'};
  if (!labels[advice.mode]) return null;
  return <aside className="bc-k" aria-label="Captain Byte coaching"><span className="bc-k-sprite" aria-hidden="true">▣</span><div><small>CAPTAIN BYTE</small><h3>{labels[advice.mode]}</h3><p>{advice.reason}</p>{advice.optional_family && typeof onPractice==='function' && <button onClick={()=>onPractice(advice.optional_family)}>Optional practice →</button>}<small>Coaching suggestion · not a mastery score</small></div></aside>;
}
