"""Teaching-only projection. Host must authorize and load canonical reviewed revision."""
def project_scene(record, revision):
    if record.get('trust_state') != 'TRUSTED' or record.get('publication_state') != 'PUBLISHED':
        raise PermissionError('Unavailable')
    if not isinstance(revision,str) or not revision: raise ValueError('Missing revision')
    w=record['worked_example']; code=w['code']; lines=code.split('\n')
    # Only the worked teaching example, never quiz or independent answers.
    focus=[i+1 for i,line in enumerate(lines) if line.strip() and not line.lstrip().startswith('#include')]
    return {'id':record['id']+'.byte','revision':revision,'title':record['topic'],'code':code,'frames':[
        {'kind':'explain','lines':[],'narration':record['purpose']},
        {'kind':'explain','lines':focus,'narration':record['intuition']},
        {'kind':'predict','lines':focus,'narration':'Trace the worked example before revealing its output.','prompt':'What output do you expect, and why?'},
        {'kind':'reveal','lines':focus,'narration':w['explanation'],'output':w['expected_output']},
        {'kind':'explain','lines':[],'narration':record['repair']['feedback']}
    ]}
