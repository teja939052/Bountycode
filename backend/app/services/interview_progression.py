"""Interview turn policy for the existing interview session owner.
Question IDs are reviewed content; follow-up is AI-generated formative dialogue.
Never converts LLM output into authoritative placement readiness or hiring scores.
"""
from dataclasses import dataclass,replace
try:
    from .contextual_coaching import CoachingContext,Fact,coach
except ImportError:
    from contextual_coaching import CoachingContext,Fact,coach

@dataclass(frozen=True)
class InterviewQuestion:
    id:str
    version:str
    skill:str
    prompt:str
    trust:str
    publication:str
    companies:tuple[str,...]
    rubric_objectives:tuple[str,...]  # public evaluation dimensions, no answer key

@dataclass(frozen=True)
class InterviewTurn:
    question_id:str
    version:str
    followups:int=0
    revision:int=0
    status:str='awaiting_answer'


def select_question(company, catalog, skill_priority, seen_ids):
    """Select real question from target role's server-filtered interview catalog."""
    eligible=[q for q in catalog if q.id not in seen_ids and company in q.companies and q.trust=='TRUSTED' and q.publication=='PUBLISHED']
    return min(eligible,key=lambda q:(-skill_priority.get(q.skill,0),q.id),default=None)

async def propose_followup(turn,question,answer,prior_answers,*,ai_complete,user_id=None,maximum_followups=2):
    if turn.status!='awaiting_answer' or turn.question_id!=question.id or turn.version!=question.version or question.trust!='TRUSTED' or question.publication!='PUBLISHED': raise ValueError('invalid interview turn')
    if type(maximum_followups) is not int or not 0<=maximum_followups<=3 or not isinstance(answer,str) or not answer.strip() or len(answer)>4000: raise ValueError('invalid answer/policy')
    if turn.followups>=maximum_followups:return {'status':'next_reviewed_question','turn':replace(turn,status='finished',revision=turn.revision+1)}
    facts=tuple(Fact(f'prior{i}',str(a)[:1000]) for i,a in enumerate(prior_answers[-3:]))
    ctx=CoachingContext(question.skill,'; '.join(question.rubric_objectives),question.prompt,'interview',facts)
    result=await coach(ctx,answer,ai_complete=ai_complete,user_id=user_id)
    if result['status']!='ai_guidance':return {'status':'next_reviewed_question','turn':replace(turn,status='finished',revision=turn.revision+1),'reason':'AI follow-up unavailable'}
    return {'status':'followup_proposed','question':result['message'],'turn':replace(turn,followups=turn.followups+1,revision=turn.revision+1),'model':result.get('model')}
