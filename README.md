# VALORANT Round-Event Analytics

![Project cover](docs/cover.png)

Synthetic VALORANT-style events used to demonstrate relational integrity, duplicate detection and rejected-record quarantine.

Standalone Python + SQL project by David Fu, developed with AI assistance as an educational portfolio. It runs independently of the other sports repositories.

## Run

Python 3.10+; pipelines need no external packages or API keys. Run from this repository folder.

```sh
python projects/run_all.py
python -m unittest discover -s tests -v
```

Bundled data supports offline execution. Generated databases and reports are excluded from Git.

This project has no Streamlit UI. Inspect the generated CSV/JSON reports and SQLite database under `projects/valorant/output/`. No real VCT results or Riot/GRID feed is included.

## Understand the project

- [Project documentation](projects/valorant/README.md)
- [PDF walkthrough](docs/walkthrough.pdf)
- [Source and SQL](projects/valorant/)

The PDF was written for the combined portfolio: substitute this checkout folder for its original Windows folder. F1/NFL project switching no longer applies; the standalone app opens its own sport directly. Commands using `projects/valorant/` remain valid. Some original documentation links refer to the combined portfolio, available at https://github.com/davidLfu/sports-data-portfolio.

Cover artwork is an illustration, not an application screenshot. These are descriptive educational tools, not production or live services. See project documentation for data provenance and metric limitations.
