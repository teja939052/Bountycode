"""Read-only host adapter. No evidence, reward, grading or scheduler ownership."""
from math import isfinite

def published(record):
    return record.get('trust_status')=='TRUSTED' and record.get('publication_status')=='PUBLISHED'

def lesson_projection(record, canonical_id):
    if not canonical_id or record.get('canonical_skill_id')!=canonical_id or not published(record): return None
    return {k:record[k] for k in ('planning_id','topic','domain','concept','trace','activities')}

def tutor_context(lesson, activity_id, hint_level, approved_hints):
    if not lesson or type(hint_level) is not int or not 0<=hint_level<=2: raise ValueError('invalid context')
    activity=next((a for a in lesson['activities'] if a['id']==activity_id),None)
    if not activity: raise ValueError('unknown activity')
    hints=approved_hints[:hint_level]
    return {'topic':lesson['topic'],'concept':lesson['concept'],'activity_prompt':activity['prompt'],'hints':hints,'instruction':'Explain only the supplied material. Do not grade, reveal reference answers, grant rewards or select next actions.'}

def journey_projection(plan, progress, rewards):
    """Inputs must be authenticated user-scoped canonical projections."""
    def number(v): return v if type(v) in (int,float) and isfinite(v) and v>=0 else None
    return {'today':plan.get('today',[]),'tomorrow':plan.get('tomorrow',[]),'next_action':plan.get('next_action'),'mastery':progress.get('mastery',{}),'readiness':progress.get('readiness'),'due_reviews':number(progress.get('due_reviews')),'xp':number(rewards.get('xp')),'streak':number(rewards.get('streak')),'missions':rewards.get('missions',[])}
