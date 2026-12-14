---
name: curated-dataset-viewer
description: >-
  Presents curated scientific datasets (output of dataset-curator) as local
  files: flattened CSV, a per-cell provenance CSV, a Markdown summary, and a
  self-contained sortable/filterable HTML table whose cells link to their source
  page and show the verbatim source quote. Use when showing curation results,
  exporting them to CSV/Excel, or reporting the progress of a curation run.
metadata:
  publisher: google
  migrated_from: Antigravity scientific-literature plugin (curated_dataset_viewer sidecar)
---

# Curated Dataset Report (Claude Code edition)

> Migration note: the Antigravity version showed the dataset in a `sidecar://`
> side pane through the `dataset_viewer` MCP server (`open_run`, `update_run`,
> `set_view`, `get_progress`, `clear_run`). Claude Code has no such pane, so this
> skill renders the dataset into local files and reports paths and a summary.
> The `provenance` model (dataset-curator Section 1) is unchanged, and
> `verify_provenance.py` remains the source of truth for verification.

For one record or a few values, answer in chat instead.

## Rendering a dataset

```bash
uv run "~/.claude/skills/curated-dataset-viewer/scripts/render_dataset_report.py" <dataset.json> [more.json ...] [--out_dir <dir>] [--stem <name>]
```

Accepts a JSON list of records or a wrapper object (`answer`, `records`,
`data`, `results`, `rows`). For `<stem>` (default: first input's stem) it
writes, next to the input unless `--out_dir` is set:

| File | Content |
| --- | --- |
| `<stem>.csv` | Data columns, nested objects flattened as `a.b`; `provenance` excluded. UTF-8 BOM so Excel opens it correctly. |
| `<stem>.provenance.csv` | One row per (record, column) source: `paper_id`, `file_path`, `source_type`, `page_number`, `sheet_name`, `row_index`, `row_anchor`, verbatim `target_text`, `normalized`, `box`. |
| `<stem>.report.md` | Record counts per paper, verification status (reads `<input>.verification_report.json` when present: verified / rejected counts and first failures), records lacking provenance, preview of first rows. |
| `<stem>.report.html` | Sortable, filterable table. Cells with per-field provenance are underlined: hover shows the verbatim quote; click opens the source file (`file:///…pdf#page=N`). |

It prints a JSON summary (records, columns, per-paper counts,
`verification_status`: `verified`, `verified with rejections`, or
`UNVERIFIED first pass`).

If the user wants `.xlsx`, convert the CSV with a short `uv run --with pandas
--with openpyxl` script; keep `provenance.csv` as a second sheet.

## Replying

-   State record count, paper count and the `verification_status`. For an
    `UNVERIFIED first pass`, include the dataset-curator disclaimer that this is
    unverified LLM output and ask whether to run provenance verification.
-   If records were rejected by `verify_provenance.py`, give the count and the
    main failure reasons.
-   Link the four files as Markdown links. Do not paste the table.
-   Optionally open `<stem>.report.html` in the built-in browser pane
    (`mcp__Claude_Browser__preview_start` with its `file:///` URL).

## Progress of a running curation (replaces the "Pipeline" tab)

There is no live pane. During long runs, report progress from disk instead:

-   Papers planned: lines in `paper_ids.txt` (if written) or targets passed to
    `get_papers.py`.
-   Downloaded: folders in `data/downloads/` with a `main.pdf`/`main.xml`
    (per-paper `logs.json`).
-   Processed: `data/downloads/<id>/processed/paper_manifest.json` present.
-   Curated: `curation_outputs/<id>.json` files (skip `*.raw.json`,
    `*.verification_report.json`).
-   Sub-agents: the Agent tool's completion notifications.

Give a one-line status (e.g. `12/40 papers curated, 3 failed downloads`) and
re-render the merged dataset after each batch so the user can open it early.
