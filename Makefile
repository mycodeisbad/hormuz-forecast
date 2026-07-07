.PHONY: run test lock

run:
	python -m src.model

test:
	pytest tests/

lock:
	python -m piptools compile pyproject.toml -o requirements.lock
