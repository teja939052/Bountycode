from pathlib import Path

def test_assessment_engine_export():
    from app.services.assessment_engine import (
        engine, AssessmentEngine, get_assessment_engine
    )
    assert isinstance(engine, AssessmentEngine)
    assert get_assessment_engine() is engine
    assert callable(engine.create_session)
    assert callable(engine.submit_answer)

def test_content_corpus_path_export():
    from app.services import content_corpus
    assert isinstance(content_corpus._KNOWLEDGE_DIR, Path)
    assert content_corpus._CORPUS_FILE == (
        content_corpus._KNOWLEDGE_DIR / "corpus.json"
    )
