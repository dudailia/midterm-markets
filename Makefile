PY := PYTHONPATH=src uv run python
SITE_DATA_DIR ?= $(HOME)/iliaduda-site/public/data

.PHONY: data build analyze figures site-data summary test all groundtruth

data:
	$(PY) -m mm.discover
	$(PY) -m mm.races
	$(PY) -m mm.pull_prices
	$(PY) -m mm.verify_raw

build:
	$(PY) -m mm.races
	$(PY) -m mm.build

groundtruth:
	$(PY) -m mm.groundtruth

analyze:
	$(PY) -m mm.analyze

figures:
	$(PY) -m mm.figures

site-data:
	@echo "site-data -> $(subst $(HOME),~,$(SITE_DATA_DIR))"
	@SITE_DATA_DIR=$(SITE_DATA_DIR) $(PY) -m mm.site_data

summary:
	$(PY) -m mm.summary_pdf

test:
	PYTHONPATH=src uv run pytest -q

all: data build analyze figures site-data test
