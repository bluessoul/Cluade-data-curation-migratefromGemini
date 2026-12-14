# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Renders a curated dataset as local files (replaces the Antigravity sidecar).

Input: one or more JSON files holding a record list (or {"answer": [...]},
{"records": [...]}, {"data": [...]}). Each record may carry `provenance`
(object or list), per dataset-curator.

Outputs (next to the first input unless --out_dir is given), for <stem>:

  <stem>.csv               data columns flattened (a.b for nested), no provenance; UTF-8 BOM
  <stem>.provenance.csv    one row per (record, column) source: file, page, sheet/row,
                           verbatim target_text, normalized value, box
  <stem>.report.md         summary: record counts per paper, verification report totals,
                           records without provenance, preview of first rows
  <stem>.report.html       self-contained sortable/filterable table; each row links to its
                           source (file:///…pdf#page=N) and shows source quotes on hover

Prints a JSON summary on stdout.
"""

from __future__ import annotations

import argparse
import collections
import csv
import html
import json
import pathlib
import sys

WRAPPERS = ('answer', 'records', 'data', 'results', 'rows')


def load_records(path: pathlib.Path) -> list[dict]:
  data = json.loads(path.read_text(encoding='utf-8'))
  if isinstance(data, dict):
    for k in WRAPPERS:
      if isinstance(data.get(k), list):
        data = data[k]
        break
    else:
      data = [data]
  return [r for r in data if isinstance(r, dict)]


def flatten(rec: dict, prefix: str = '') -> dict:
  out = {}
  for k, v in rec.items():
    if not prefix and k in ('provenance',):
      continue
    key = f'{prefix}{k}'
    if isinstance(v, dict):
      out.update(flatten(v, key + '.'))
    elif isinstance(v, list):
      out[key] = json.dumps(v, ensure_ascii=False) if any(isinstance(x, (dict, list)) for x in v) else '; '.join(map(str, v))
    else:
      out[key] = v
  return out


def provenance_rows(rec_idx: int, rec: dict) -> list[dict]:
  provs = rec.get('provenance')
  if not provs:
    return []
  provs = provs if isinstance(provs, list) else [provs]
  rows = []
  for p in provs:
    if not isinstance(p, dict):
      continue
    base = {k: p.get(k) for k in ('paper_id', 'file_path', 'source_type', 'page_number', 'row_anchor')}
    tl = p.get('table_locator') or {}
    entries = [('(record)', p)] + list((p.get('fields') or {}).items())
    for col, f in entries:
      if not isinstance(f, dict) or (col != '(record)' and not f):
        continue
      ftl = f.get('table_locator') or tl
      rows.append({
          'record': rec_idx + 1,
          'column': col,
          'paper_id': f.get('paper_id', base['paper_id']),
          'file_path': f.get('file_path', base['file_path']),
          'source_type': f.get('source_type', base['source_type']),
          'page_number': f.get('page_number', base['page_number']),
          'sheet_name': ftl.get('sheet_name') if isinstance(ftl, dict) else None,
          'row_index': ftl.get('row_index') if isinstance(ftl, dict) else None,
          'row_anchor': f.get('row_anchor', base['row_anchor']),
          'target_text': f.get('target_text'),
          'normalized': f.get('normalized'),
          'box': json.dumps(f.get('box')) if f.get('box') else None,
      })
  return rows


def source_href(row: dict) -> str | None:
  fp = row.get('file_path')
  if not fp:
    return None
  uri = pathlib.Path(fp).resolve().as_uri()
  if str(fp).lower().endswith('.pdf') and row.get('page_number'):
    uri += f'#page={row["page_number"]}'
  return uri


def write_csv(path: pathlib.Path, rows: list[dict], cols: list[str]) -> None:
  with path.open('w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
    w.writeheader()
    for r in rows:
      w.writerow({c: '' if r.get(c) is None else r.get(c) for c in cols})


def main() -> None:
  ap = argparse.ArgumentParser(description=__doc__)
  ap.add_argument('inputs', nargs='+', help='curated dataset JSON file(s)')
  ap.add_argument('--out_dir', default=None)
  ap.add_argument('--stem', default=None, help='output stem (default: first input stem)')
  args = ap.parse_args()

  paths = [pathlib.Path(p).resolve() for p in args.inputs]
  records, origin = [], []
  for p in paths:
    rs = load_records(p)
    records += rs
    origin += [p.name] * len(rs)
  out_dir = pathlib.Path(args.out_dir).resolve() if args.out_dir else paths[0].parent
  out_dir.mkdir(parents=True, exist_ok=True)
  stem = args.stem or paths[0].stem

  flat = [flatten(r) for r in records]
  cols: list[str] = []
  for r in flat:
    cols += [c for c in r if c not in cols]
  prov = [row for i, r in enumerate(records) for row in provenance_rows(i, r)]
  prov_cols = ['record', 'column', 'paper_id', 'file_path', 'source_type', 'page_number',
               'sheet_name', 'row_index', 'row_anchor', 'target_text', 'normalized', 'box']
  write_csv(out_dir / f'{stem}.csv', flat, cols)
  write_csv(out_dir / f'{stem}.provenance.csv', prov, prov_cols)

  per_paper = collections.Counter(
      (r.get('provenance') or {}).get('paper_id') if isinstance(r.get('provenance'), dict)
      else ((r.get('provenance') or [{}])[0] or {}).get('paper_id') for r in records)
  no_prov = [i + 1 for i, r in enumerate(records) if not r.get('provenance')]
  with_fields = sum(1 for i in range(len(records)) if any(p['record'] == i + 1 and p['column'] != '(record)' for p in prov))

  reports = []
  for p in paths:
    rep = p.with_name(p.name + '.verification_report.json')
    if rep.is_file():
      try:
        reports.append(json.loads(rep.read_text(encoding='utf-8')))
      except json.JSONDecodeError:
        pass
  verified = sum(r.get('verified_records', 0) for r in reports)
  rejected = sum(r.get('rejected_records', 0) for r in reports)
  failures = [f for r in reports for f in (r.get('failures') or [])][:20]

  summary = {
      'records': len(records),
      'columns': len(cols),
      'records_per_paper': {str(k): v for k, v in per_paper.most_common()},
      'records_without_provenance': len(no_prov),
      'records_with_per_field_provenance': with_fields,
      'verification_reports': len(reports),
      'verified_records': verified if reports else None,
      'rejected_records': rejected if reports else None,
      'verification_status': ('verified' if reports and not rejected else
                              'verified with rejections' if reports else
                              'UNVERIFIED first pass'),
  }

  md = [f'# Curated dataset: {stem}', '',
        f'- Records: **{len(records)}**, columns: {len(cols)}, sources: {", ".join(sorted(set(origin)))}',
        f'- Provenance status: **{summary["verification_status"]}**'
        + (f' (verified {verified}, rejected {rejected})' if reports else ''),
        f'- Records with per-field provenance: {with_fields}; without any provenance: {len(no_prov)}'
        + (f' (rows {no_prov[:20]})' if no_prov else ''), '',
        '## Records per paper', '', '| paper_id | records |', '|---|---|']
  md += [f'| {k} | {v} |' for k, v in summary['records_per_paper'].items()]
  if failures:
    md += ['', '## Verification failures (first 20)', '']
    md += [f'- {json.dumps(f, ensure_ascii=False)[:300]}' for f in failures]
  show = cols[:8]
  md += ['', f'## Preview (first 15 rows, {len(show)} of {len(cols)} columns)', '',
         '| ' + ' | '.join(show) + ' |', '|' + '---|' * len(show)]
  for r in flat[:15]:
    md.append('| ' + ' | '.join(str(r.get(c, '')).replace('|', '\\|')[:60] for c in show) + ' |')
  md += ['', f'Full table: `{stem}.csv`; per-cell sources: `{stem}.provenance.csv`; '
         f'interactive view: `{stem}.report.html`.']
  (out_dir / f'{stem}.report.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

  # HTML
  prov_by_rec = collections.defaultdict(list)
  for p in prov:
    prov_by_rec[p['record']].append(p)
  head = '<th>#</th><th>source</th>' + ''.join(f'<th>{html.escape(c)}</th>' for c in cols)
  body = []
  for i, r in enumerate(flat, 1):
    ps = prov_by_rec.get(i, [])
    by_col = {p['column']: p for p in ps}
    rec_p = by_col.get('(record)') or (ps[0] if ps else {})
    href = source_href(rec_p) if rec_p else None
    src = (f'<a href="{html.escape(href)}">{html.escape(pathlib.Path(rec_p["file_path"]).name)}'
           f'{" p." + str(rec_p["page_number"]) if rec_p.get("page_number") else ""}</a>') if href else '—'
    tds = [f'<td>{i}</td><td>{src}</td>']
    for c in cols:
      v = html.escape('' if r.get(c) is None else str(r.get(c)))
      p = by_col.get(c)
      if p and (p.get('target_text') or p.get('file_path')):
        tip = html.escape(f'Source: {p.get("target_text") or ""} | {pathlib.Path(p.get("file_path") or "").name} '
                          f'p.{p.get("page_number") or "-"} {p.get("sheet_name") or ""} {p.get("row_index") or ""}')
        h = source_href(p)
        v = (f'<a class="g" title="{tip}" href="{html.escape(h)}">{v}</a>' if h else f'<span class="g" title="{tip}">{v}</span>')
      tds.append(f'<td>{v}</td>')
    body.append('<tr>' + ''.join(tds) + '</tr>')
  page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(stem)}</title>
<style>body{{font:13px system-ui,sans-serif;margin:20px}}table{{border-collapse:collapse}}th,td{{border:1px solid #ddd;padding:4px 6px;vertical-align:top}}
th{{background:#f4f4f4;position:sticky;top:0;cursor:pointer}}.g{{text-decoration:none;border-bottom:1px dotted #0a6;color:inherit}}input{{padding:6px;width:340px}}</style></head><body>
<h2>{html.escape(stem)} — {len(records)} records — {html.escape(summary['verification_status'])}</h2>
<p>Cells underlined in green have per-field provenance: hover for the verbatim source text, click to open the source file at its page.</p>
<input id="q" placeholder="Filter rows…" oninput="f()"><table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>
<script>function f(){{const q=document.getElementById('q').value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>r.style.display=r.innerText.toLowerCase().includes(q)?'':'none')}}
document.querySelectorAll('th').forEach(th=>th.onclick=()=>{{const tb=th.closest('table').tBodies[0],rows=[...tb.rows],d=th.dataset.d=th.dataset.d==='1'?'0':'1';
rows.sort((a,b)=>a.cells[th.cellIndex].innerText.localeCompare(b.cells[th.cellIndex].innerText,undefined,{{numeric:true}})*(d==='1'?1:-1));rows.forEach(r=>tb.appendChild(r))}})</script></body></html>"""
  (out_dir / f'{stem}.report.html').write_text(page, encoding='utf-8')

  summary['files'] = {n: str(out_dir / n) for n in (f'{stem}.report.md', f'{stem}.report.html', f'{stem}.csv', f'{stem}.provenance.csv')}
  print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
  sys.exit(main())
