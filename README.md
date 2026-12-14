# Claude data curation skill (migrated from Gemini)

`dataset-curator` is an agent skill that extracts structured data points, measurements and annotations from scientific papers into strict JSON schemas. Every record carries a `provenance` object, and `scripts/verify_provenance.py` checks each value against the downloaded source files.

The skill was originally published by Google for Gemini / Antigravity and has been adapted here for Claude Code (subagent delegation through the `Agent` tool, Claude Code paths).

## Contents

```
dataset-curator/
  SKILL.md                    # the skill instructions
  scripts/
    verify_provenance.py      # deterministic provenance verification
    pdf_provenance.py
    tabular_provenance.py
    text_provenance.py
    provenance_utils.py
    file_parsers.py
```

## Install in Claude Code

Copy the `dataset-curator` folder into your skills directory:

```bash
git clone https://github.com/bluessoul/Cluade-data-curation-migratefromGemini.git
cp -r Cluade-data-curation-migratefromGemini/dataset-curator ~/.claude/skills/
```

The skill expects the companion skills `paper-finder`, `paper-processing`, `curated-dataset-viewer` and (optionally) `literature-search-openalex` to be installed as well. Scripts are run with [uv](https://docs.astral.sh/uv/).

## License

Apache License 2.0, see [LICENSE](LICENSE). The scripts keep their original `Copyright 2026 Google LLC` notices.
