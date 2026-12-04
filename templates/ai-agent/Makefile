.PHONY: install playground eval test validate

install:
	python3 -m pip install -r requirements.txt

playground:
	adk web .

eval:
	adk eval ./app tests/eval/evalsets/smoke.evalset.json \
		--config_file_path=tests/eval/eval_config.json \
		--print_detailed_results

test:
	pytest -v tests/unit

validate:
	python3 scripts/validate_project.py
