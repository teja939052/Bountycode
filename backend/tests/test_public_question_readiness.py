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


def test_formative_coverage_excludes_reserved_and_counts_solution_union():
    row = {'format':'single','canonical_skill':'coding.variables','estimated_minutes':1,
           'explicit_formative_single':True,'nonempty_hints':True,'public_option_count_supported':True,
           'valid_neutral_visual_metadata':True,'valid_guided_solution_metadata':True,
           'valid_walkthrough_metadata':True}
    report = summarize({'banks':[{'items':[row,{**row,'explicit_formative_single':False,'assessment_only':True}]},
                                  {'items':[],'error':'unreadable'}],
                        'duplicate_question_ids':{}}, {})
    assert report['banks_not_scanned'] == 1
    assert report['candidate_formats'] == {'single':2}
    assert report['formative_candidate_metadata']['valid_post_answer_visual_metadata'] == 1
    assert report['formative_candidate_metadata']['explicit_formative_single_records'] == 1
    assert report['formative_metadata_is_release_evidence'] is False
