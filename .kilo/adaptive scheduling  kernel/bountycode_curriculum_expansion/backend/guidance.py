"""Optional guided decisions in exploration. Never assessment evidence."""
from .advanced import LANG

def decision(scene):
    f=scene['family'];frames=scene.get('frames');tick=scene.get('tick',0)
    if not frames or tick>=len(frames)-1:return None
    current=frames[tick];nxt=frames[tick+1]
    if f=='bubble' and current['message'].startswith('Compare '):
        i,j=current['active'];x,y=current['values'][i],current['values'][j]
        return {'prompt':f'Should {x} and {y} exchange positions for ascending order?', 'choices':['Keep order','Exchange'], 'correct':int(x>y), 'why':f'An adjacent inversion exists exactly when {x} > {y}.'}
    if f in LANG and current.get('line')==1:
        alias=current['alias'];return {'prompt':'Does a write through b change the storage or object also referenced by a?', 'choices':['No','Yes'], 'correct':int(alias),'why':'Both names share storage/object.' if alias else 'The two names refer to independent storage/objects.'}
    return None

def public_decision(scene):
    d=decision(scene)
    return {k:d[k] for k in ('prompt','choices')} if d else None
