# All backend tests run independently so one collection error cannot hide the rest.
PYTHON ?= python
PYTEST ?= $(PYTHON) -m pytest
NPM ?= npm

# A local test database only. The test runner also validates the URL.
export SUPABASE_DB_URL ?= postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/bountycode_test
export APP_ENVIRONMENT ?= development

.PHONY: test test-backend test-backend-unit test-backend-integration test-e2e test-frontend test-content clean
test: test-backend test-frontend

test-backend:
	cd backend && $(PYTHON) scripts/run_all_tests.py

# Retain focused commands for development; the full suite is the release gate.
test-backend-unit:
	cd backend && $(PYTEST) tests/ -q --tb=short --continue-on-collection-errors

test-backend-integration:
	cd backend && $(PYTEST) tests/test_postgres_exam.py tests/test_postgres_academy.py tests/test_foundation_planner_postgres.py tests/test_independent_assessment_postgres.py tests/test_founder_analytics_postgres.py tests/test_compiler_service.py tests/test_oa_repair_loop_evidence.py tests/test_world_complete_xp.py -q --tb=short --continue-on-collection-errors

test-e2e:
	cd backend && $(PYTEST) tests/test_e2e_core_loop.py tests/test_e2e_learner_journey.py -q --tb=short --continue-on-collection-errors

test-content:
	cd backend && $(PYTEST) tests/test_quiz_session_integrity.py tests/test_quiz_time_limits.py tests/test_core.py tests/test_learning_release_audit.py -q --tb=short --continue-on-collection-errors

test-frontend:
	cd frontend && $(NPM) test
	cd frontend && $(NPM) run typecheck
	cd frontend && $(NPM) run build

clean:
	cd backend && rm -rf .pytest_cache __pycache__ test-evidence
	cd frontend && rm -rf node_modules/.cache dist
