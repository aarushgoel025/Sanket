.PHONY: setup test lint smoke pilot build eval eval-real eval-subset report stats audit-prep audit-ui audit-single audit-score demo demo-streamlit dev-ui dev-api build-ui verify-all

setup:
	pip install -r requirements.txt && playwright install --with-deps chromium

test:
	python -m pytest -q

lint:
	python -m ruff check . && python -m ruff format --check .

smoke:
	python scripts/smoke_test.py

pilot:
	python scripts/smoke_test.py && python -m sanket.cli pilot

build:
	python -m sanket.cli build --all-venues --multihop

export:
	python -m sanket.cli export --format rlvr

eval:
	python -m sanket.cli eval

eval-real:
	python -m sanket.cli eval --set real

eval-subset:
	python -m sanket.cli eval --subset data/eval_subset.json

report:
	python -m sanket.cli report

stats:
	python scripts/gen_stats.py && python scripts/update_readme.py

audit-prep:
	python scripts/audit_make.py

audit-ui:
	python scripts/make_audit_ui.py

audit-single:
	python scripts/audit_single_score.py data/audit/auditor_A.csv

audit-score:
	python scripts/audit_score.py

build-ui:
	cd frontend && npm install && npm run build

dev-ui:
	cd frontend && npm run dev

dev-api:
	python -m uvicorn sanket.api.main:app --reload --port 8000

demo:
	@if [ ! -f frontend/dist/index.html ]; then $(MAKE) build-ui; fi
	python -m uvicorn sanket.api.main:app --host 0.0.0.0 --port 8501

demo-streamlit:
	python -m streamlit run demo/app.py --server.port 8501 --server.address 0.0.0.0

verify-all: lint test smoke
