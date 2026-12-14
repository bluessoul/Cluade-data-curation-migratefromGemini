# Claude data curation skills (migrated from Gemini)

Two agent skills for building structured datasets from scientific papers, adapted for Claude Code:

- **`dataset-curator`** extracts data points, measurements and annotations from papers into strict JSON schemas. Every record carries a `provenance` object, and `scripts/verify_provenance.py` checks each value against the downloaded source files.
- **`curated-dataset-viewer`** renders the curated dataset as local files: a flattened CSV, a per-cell provenance CSV, a Markdown summary and a self-contained sortable/filterable HTML table whose cells link to their source page and show the verbatim quote.

Both skills were originally published by Google for Gemini / Antigravity. The Claude Code versions use subagent delegation through the `Agent` tool and Claude Code paths, and the viewer writes report files instead of using Antigravity's side pane.

## Contents

```
dataset-curator/
  SKILL.md                    # curation workflow
  scripts/
    verify_provenance.py      # deterministic provenance verification
    pdf_provenance.py
    tabular_provenance.py
    text_provenance.py
    provenance_utils.py
    file_parsers.py
curated-dataset-viewer/
  SKILL.md                    # how to render and report a dataset
  scripts/
    render_dataset_report.py  # writes the CSV, provenance CSV, Markdown and HTML reports
```

## Install in Claude Code

Copy both folders into your skills directory:

```bash
git clone https://github.com/bluessoul/Cluade-data-curation-migratefromGemini.git
cp -r Cluade-data-curation-migratefromGemini/dataset-curator Cluade-data-curation-migratefromGemini/curated-dataset-viewer ~/.claude/skills/
```

`dataset-curator` also expects the skills `paper-finder`, `paper-processing` and (optionally) `literature-search-openalex`. Scripts are run with [uv](https://docs.astral.sh/uv/).

## License

Apache License 2.0, see [LICENSE](LICENSE). The `dataset-curator` scripts keep their original `Copyright 2026 Google LLC` notices.
