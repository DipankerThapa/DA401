"""Inspect the OFF export in chunks.

Run: python3 code/inspect_off.py
Requires pandas. Does not define claims, analytical categories, or exclusions.
"""
import argparse
import csv
import gzip
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

import pandas as pd

# Source location
ROOT = Path(__file__).resolve().parents[1]


# Read the export in chunks and summarize field coverage
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--input',
        type=Path,
        default=ROOT / 'data/raw/en.openfoodfacts.org.products.csv.gz'
    )
    parser.add_argument('--output', type=Path, default=ROOT / 'data/audit')
    parser.add_argument('--limit', type=int, help='Exploratory prefix only; never representative')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    total = 0
    populated_counts = None
    grade_counts = Counter()
    label_counts = Counter()
    category_counts = Counter()
    country_counts = Counter()
    peak_chunk = 0
    for chunk in pd.read_csv(
        args.input,
        sep='\t',
        dtype=str,
        keep_default_na=False,
        quoting=csv.QUOTE_NONE,
        chunksize=10000,
        nrows=args.limit
    ):
        if populated_counts is None:
            columns = list(chunk.columns)
            populated_counts = pd.Series(0, index=columns, dtype='int64')
            chunk.head(10).to_csv(args.output / 'first_10_rows.tsv', sep='\t', index=False)
            (args.output / 'columns.json').write_text(json.dumps(columns, indent=2))
            print(f'Actual header: {len(columns)} columns', flush=True)
        populated_counts += chunk.apply(lambda s: s.str.strip().ne('').sum())
        peak_chunk = max(peak_chunk, int(chunk.memory_usage(deep=True).sum()))
        for (field, counter) in [
            ('labels_tags', label_counts),
            ('categories_tags', category_counts),
            ('countries_tags', country_counts)
        ]:
            if field in chunk:
                for value in chunk[field]:
                    counter.update(set((t.strip() for t in value.split(',') if t.strip())))
        for field in ['nutriscore_grade', 'nutrition_grade_fr', 'nutrition_grades']:
            if field in chunk:
                grade_counts.update(((field, value or '<blank>') for value in chunk[field]))
        total += len(chunk)
        if total % 250000 == 0:
            print(f'{total:,} rows inspected in {time.monotonic() - started:.0f}s', flush=True)
    if populated_counts is None:
        raise ValueError('No data rows found')
    profile = pd.DataFrame({'field': columns, 'populated': populated_counts.values})
    profile['blank'] = total - profile.populated
    profile['blank_pct'] = 100 * profile.blank / total
    profile['import_dtype'] = 'object (raw text preserved deliberately)'
    profile.to_csv(args.output / 'field_profile.csv', index=False)
    for (name, counter) in [
        ('label_tags', label_counts),
        ('category_tags', category_counts),
        ('country_tags', country_counts)
    ]:
        pd.DataFrame(counter.most_common(), columns=['tag', 'products']).to_csv(args.output / f'{name}.csv', index=False)
    pd.DataFrame(
        [(field, grade, n) for ((field, grade), n) in grade_counts.items()],
        columns=['field', 'value', 'products']
    ).to_csv(args.output / 'grade_values.csv', index=False)
    digest = None
    if not args.limit:
        h = hashlib.sha256()
        with args.input.open('rb') as source:
            for block in iter(lambda: source.read(8 * 1024 * 1024), b''):
                h.update(block)
        digest = h.hexdigest()
        # Independent record-count and width check; also validates gzip integrity.
        widths = Counter()
        uncompressed_bytes = 0
        physical_lines = 0
        with gzip.open(args.input, 'rb') as source:
            for line in source:
                physical_lines += 1
                uncompressed_bytes += len(line)
                widths[line.count(b'\t') + 1] += 1
        structure = dict(
            physical_lines=physical_lines,
            field_width_counts=dict(widths),
            uncompressed_bytes=uncompressed_bytes
        )
        (args.output / 'physical_structure.json').write_text(json.dumps(structure, indent=2))
        assert widths == {len(columns): total + 1}, structure
    summary = dict(
        source_url='https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz',
        inspected_at_utc=datetime.now(timezone.utc).isoformat(),
        rows=total,
        columns=len(columns),
        full_file=args.limit is None,
        sha256=digest,
        compressed_bytes=args.input.stat().st_size,
        largest_chunk_dataframe_bytes=peak_chunk,
        seconds=round(time.monotonic() - started, 1),
        notes=[
            'Blank means empty/whitespace, not every possible missing-value sentinel.',
            'OFF writes literal quotes in tab-separated fields: quoting=csv.QUOTE_NONE.',
            'Tag counts are observed exact tokens, not finalized claim definitions.',
            'Countries and categories overlap; counts must not be added.',
            'A missing claim tag is not confirmed claim absence.',
            'Sample rows are the file prefix, not a random sample.',
            'Chunk memory is not process peak RSS or full dataset memory.'
        ]
    )
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
