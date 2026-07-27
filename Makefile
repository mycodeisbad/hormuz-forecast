.PHONY: run test lock wpsr-registration

run:
	python -m src.model

test:
	pytest tests/

lock:
	python -m piptools compile pyproject.toml -o requirements.lock

# Generate registration-format WPSR rows (specs/06 §5) for a given week —
# usage: make wpsr-registration WEEK_ENDING=2026-07-24
wpsr-registration:
	python -m scripts.generate_wpsr_registration --week-ending $(WEEK_ENDING)
