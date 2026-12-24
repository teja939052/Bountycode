from scripts.public_question_readiness import summarize


def test_reports_aggregate_counts_without_granting_release_or_exposing_records():
    report = summarize({'banks':[{'items':[{'id':'private-id','canonical_skill':None,
         'estimated_minutes':None,'assessment_only':True}, {'error':'bad'}]}, {'error':'unreadable'}],
         'duplicate_question_ids':{'private-id':['a','b']}}, {('question','private-id'):{}})
    assert report['candidate_records'] == {'source_records':2,'structurally_valid_records':1,
         'missing_canonical_skill':1,'missing_estimated_minutes':1,'marked_assessment_only':1,
         'invalid_records':1}
    assert report['public_approval_rows']['questions'] == 1
    assert report['banks_not_scanned'] == 1 and report['duplicate_ids_across_banks'] == 1
    assert report['publication_authorized'] is False and report['live_release_status'] == 'NOT_CHECKED'
    assert 'private-id' not in str(report)
