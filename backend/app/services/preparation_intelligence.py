"""Read-only learner evidence projection and activity composition.
Existing BKT, canonical evidence writer and scheduler remain authoritative.
No database writes, inferred completion, or claims of calibrated predictions.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite
from collections import Counter

@dataclass(frozen=True)
class Observation:
    encounter_id: str
    skill_id: str
    content_id: str
    purpose: str  # practice, diagnostic, assessment, transfer, retention
    score: float
    hints: int
    first_attempt: bool
    occurred_at: datetime
    misconception: str | None = None  # server-confirmed tag, not LLM speculation
    duration_seconds: int | None = None

    def __post_init__(self):
        if not all((self.encounter_id,self.skill_id,self.content_id)) or self.purpose not in {'practice','diagnostic','assessment','transfer','retention'}: raise ValueError('invalid observation identity')
        if type(self.score) not in (int,float) or not isfinite(self.score) or not 0<=self.score<=1: raise ValueError('invalid normalized score')
        if type(self.hints) is not int or self.hints<0 or type(self.first_attempt) is not bool: raise ValueError('invalid assistance')
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None: raise ValueError('timezone required')
        if self.duration_seconds is not None and (type(self.duration_seconds) is not int or self.duration_seconds<0): raise ValueError('invalid duration')

@dataclass(frozen=True)
class LearnerSignal:
    skill_id: str
    mastery: float | None  # from existing BKT service only
    independent_count: int
    accuracy: float | None
    transfer: float | None
    retention: float | None
    assisted_count: int
    misconception_counts: tuple[tuple[str,int], ...]
    last_seen: datetime | None
    median_seconds: float | None
    assessment: float | None = None


def project(skill_id, mastery, observations, *, now, window_days=60):
    """Only first, independent, unique encounters inform performance dimensions.
    Caller supplies server-verified, canonical observations; do not pass raw UI events.
    """
    from statistics import median
    if now.tzinfo is None or now.utcoffset() is None or type(window_days) is not int or window_days<=0: raise ValueError('invalid window')
    if mastery is not None and (type(mastery) not in (int,float) or not isfinite(mastery) or not 0<=mastery<=1): raise ValueError('invalid mastery')
    unique={}
    for o in observations:
        if o.skill_id!=skill_id: continue
        if o.encounter_id in unique and unique[o.encounter_id]!=o: raise ValueError('conflicting encounter evidence')
        unique[o.encounter_id]=o
    rows=[o for o in unique.values() if 0 <= (now-o.occurred_at).total_seconds() <= window_days*86400]
    independent=[o for o in rows if o.first_attempt and o.hints==0]
    def avg(items): return sum(o.score for o in items)/len(items) if items else None
    counts=Counter(o.misconception for o in independent if o.score<1 and o.misconception)
    durations=[o.duration_seconds for o in independent if o.duration_seconds is not None]
    return LearnerSignal(skill_id,mastery,len(independent),avg(independent),avg([o for o in independent if o.purpose=='transfer']),avg([o for o in independent if o.purpose=='retention']),sum(o.hints>0 for o in rows),tuple(sorted(counts.items(),key=lambda x:(-x[1],x[0]))),max((o.occurred_at for o in rows),default=None),median(durations) if durations else None,avg([o for o in independent if o.purpose=='assessment']))

@dataclass(frozen=True)
class Activity:
    id: str
    version: str
    skill_id: str
    kind: str  # diagnostic, explain, simulate, guided, independent, transfer, retention, repair
    widget: str
    minutes: int
    difficulty: float
    trust: str
    publication: str
    prerequisites_met: bool
    misconception_tags: tuple[str,...]=()
    language: str | None=None

    def __post_init__(self):
        if not all((self.id,self.version,self.skill_id,self.widget)) or self.kind not in {'diagnostic','explain','simulate','guided','independent','transfer','retention','repair'}: raise ValueError('invalid activity')
        if type(self.minutes) is not int or self.minutes<=0 or type(self.difficulty) not in (int,float) or not 0<=self.difficulty<=1: raise ValueError('invalid activity cost/difficulty')


def compose_next(signal, activities, *, remaining_minutes, seen_ids=(), language=None, retention_due=False):
    """Rank real reviewed activities for the selected mission's skill, not another daily planner.
    Call again after new evidence. Never assumes future learning or invents content.
    """
    if type(remaining_minutes) is not int or remaining_minutes<0: raise ValueError('invalid budget')
    seen=set(seen_ids); tags=dict(signal.misconception_counts)
    unknown=signal.mastery is None or signal.independent_count<2
    if retention_due: order=['retention','repair','independent','simulate','guided','explain','diagnostic','transfer']
    elif unknown: order=['diagnostic','simulate','explain','guided','independent','repair','transfer','retention']
    elif tags and max(tags.values())>=2: order=['repair','simulate','guided','independent','explain','transfer','diagnostic','retention']
    elif signal.mastery<.45: order=['simulate','explain','guided','repair','independent','diagnostic','transfer','retention']
    elif signal.mastery<.75: order=['independent','guided','simulate','transfer','repair','diagnostic','retention','explain']
    else: order=['transfer','independent','retention','repair','diagnostic','simulate','guided','explain']
    fit=.3 if unknown else min(.9,max(.2,signal.mastery+.1))
    eligible=[]; ids=set()
    for a in activities:
        if a.id in ids: raise ValueError('duplicate activity ID')
        ids.add(a.id)
        if a.skill_id!=signal.skill_id or a.id in seen or a.trust!='TRUSTED' or a.publication!='PUBLISHED' or a.minutes>remaining_minutes or (a.language and a.language!=language): continue
        if not a.prerequisites_met and a.kind not in {'diagnostic','explain'}: continue
        matched=sum(tags.get(t,0) for t in set(a.misconception_tags))
        score=(len(order)-order.index(a.kind))*2 + min(matched,4)*.8 - abs(a.difficulty-fit)*2
        eligible.append((score,a,matched))
    if not eligible: return {'activity':None,'reason':'No eligible reviewed activity fits the current mission.'}
    score,a,matched=sorted(eligible,key=lambda x:(-x[0],x[1].minutes,x[1].id))[0]
    reasons=[f'{a.kind} fits current evidence',f'{a.minutes} minutes within remaining budget']
    if matched: reasons.append('targets observed misconception evidence')
    if unknown: reasons.append('independent evidence is limited')
    return {'activity':a,'reason':'; '.join(reasons),'policy':'composition-v1-heuristic'}
