"""Pure teaching projection. Caller must authorize session and load reviewed revision.
No grading, persistence, trust promotion or HTTP routes here.
"""
LABS={'draft.bc3.c.08':'memory','draft.bc3.c.09':'memory','draft.bc3.c.11':'memory','draft.bc3.cpp.16':'ownership','draft.bc3b.c.03':'trace'}
def project(record, revision, encounter_id):
    if record.get('trust_state')!='TRUSTED' or record.get('publication_state')!='PUBLISHED':
        raise PermissionError('Lesson unavailable')
    if not revision or not encounter_id: raise ValueError('Server identity required')
    w=record['worked_example']; q=record['quiz']; m=record['mindmap']
    # Older maps have generic labels and no authored relationship explanations.
    # Do not fabricate descriptions or silently promote them.
    atlas=None
    if all(isinstance(n,dict) for n in m['nodes']):
        atlas={'title':m['title'],'nodes':[{k:n[k] for k in ('id','label','description')} for n in m['nodes']], 'edges':[{k:e[k] for k in ('source','target','label')} for e in m['edges']], 'recall_prompt':m['recall_prompt']}
    def activity(a):
        return {'prompt':a['prompt'],'code':a.get('code'),'options':[{'id':o['id'],'label':o['label']} for o in a.get('options',[])]}
    return {'id':record['id'],'revision':revision,'encounter_id':encounter_id,'topic':record['topic'],'language':record['language'],'purpose':record['purpose'],'intuition':record['intuition'],'example':{k:w[k] for k in ('code','expected_output','explanation')},'lab':LABS.get(record['id']), 'atlas':atlas,'quiz':activity(q),'independent':activity(record['independent']) if record.get('independent') else None,'recall':record.get('transfer') or record['repair']['prompt']}
