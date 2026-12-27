"""Aggregate-only public-question readiness report. Never publishes content.

Run from backend: python -m scripts.public_question_readiness
Source totals are candidate records, not distinct trusted/servable questions.
Live database release, review, visuals and CDN deployment remain separate gates.
"""
import json
from collections import Counter


def summarize(preflight, approvals):
    banks = preflight.get('banks')
    if not isinstance(banks, list) or not isinstance(approvals, dict):
        raise ValueError('Invalid inputs')
    totals = Counter()
    formats = Counter()
    formative = Counter()
    incomplete_banks = 0
    for bank in banks:
        if not isinstance(bank, dict) or 'error' in bank or not isinstance(bank.get('items'), list):
            incomplete_banks += 1
            continue
        for row in bank['items']:
            totals['source_records'] += 1
            if not isinstance(row, dict) or 'error' in row:
                totals['invalid_records'] += 1
                continue
            totals['structurally_valid_records'] += 1
            totals['missing_canonical_skill'] += not bool(row.get('canonical_skill'))
            totals['missing_estimated_minutes'] += row.get('estimated_minutes') is None
            totals['marked_assessment_only'] += row.get('assessment_only') is True
            formats[row.get('format', 'unknown')] += 1
            if row.get('explicit_formative_single') is True:
                formative['explicit_formative_single_records'] += 1
                for field in ('nonempty_hints', 'public_option_count_supported',
                              'valid_neutral_visual_metadata', 'valid_guided_solution_metadata',
                              'valid_walkthrough_metadata'):
                    formative[field] += row.get(field) is True
                formative['valid_post_answer_visual_metadata'] += (
                    row.get('valid_guided_solution_metadata') is True
                    or row.get('valid_walkthrough_metadata') is True
                )
    rows = Counter(kind for kind, _ in approvals)
    duplicates = preflight.get('duplicate_question_ids')
    if not isinstance(duplicates, dict):
        raise ValueError('Missing duplicate inventory')
    return {
        'status': 'NOT_RELEASED', 'publication_authorized': False,
        'mode': 'read_only_candidate_inventory', 'candidate_records': dict(totals),
        'banks_not_scanned': incomplete_banks,
        'candidate_formats': dict(formats),
        'formative_candidate_metadata': dict(formative),
        'formative_metadata_is_release_evidence': False,
        'duplicate_ids_across_banks': len(duplicates),
        'public_approval_rows': {'questions': rows['question'], 'lessons': rows['lesson']},
        'live_release_status': 'NOT_CHECKED', 'visual_coverage': 'NOT_CHECKED',
        'cdn_deployment': 'NOT_CHECKED',
    }


def main():
    from scripts.release_preflight import build_report
    from scripts.export_public_content import APPROVALS, approved_rows
    report = summarize(build_report(), approved_rows(json.loads(APPROVALS.read_text(encoding='utf-8'))))
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
