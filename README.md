<h1 align="center">CiteSpanLock</h1>

<p align="center"><strong>Verify a quote against the exact revision your retriever read.</strong></p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

<p align="center"><img src="assets/banner.svg" alt="The same six characters occur twice in window at offsets 1 and 9." width="960"></p>

**Try a shifted citation**  ·  The [retrieval log](examples/shifted.json) places `地表温度正常` at character 0. It appears twice, and neither match starts there. Run this from the checkout with Python 3.10+.

```bash
python citespanlock.py examples/shifted.json --locate --summary
```

```text
REVIEW  citations=1  issues=1  candidates=2
```

Exit `1` leaves the finding open. Drop `--summary` to see the candidate spans `[1, 7)` and `[9, 15)`. Check the surrounding sentences before choosing one.

<p align="center"><img src="assets/badges.svg" alt="Python 3.10+ · Dependencies 0 · Version 0.2.1 · Ruff 0.17.8 · License 0BSD" width="635"></p>

[Quick start](#quick-start) · [Integration](#integration) · [Data contract](#data-contract) · [CLI reference](#cli-reference) · [Scope and limits](#scope-and-limits) · [Development and verification](#development-and-verification)

## Why CiteSpanLock?

The retrieved chunk `c1` says “地表温度正常”. Change the cited revision from `r1` to `r2` and the same offsets say “地表温度异常”. The checker reports both the revision conflict and the altered quotation.

- The source was edited between retrieval and publication.
- A matching sentence exists elsewhere in the document, outside the retrieved chunk.
- A tokenizer emits UTF-8 byte positions and the caller treats them as character offsets.

![At character 4, revision r2 replaces 正 with 异.](assets/concept.svg)

## Quick start

From the repository root, use Python 3.10+ · standard library only.

```bash
python -m pip install .
citespanlock examples/safe.json --summary
python -m citespanlock examples/safe.json --json
```

To exercise a deliberate failure directly from the checkout, run the next command. Exit `1` is expected. Omit `--summary` for the full JSON report.

```bash
python citespanlock.py examples/broken.json --summary
```

![Three CLI runs compare an unchanged, revised and shifted citation.](assets/demo.svg)

[Passing report](examples/safe-report.json) · [Failing report](examples/broken-report.json) · [Original plot](assets/demo.png). Both controls use synthetic data.

## Integration

The checker indexes documents by `(id, revision)`, validates each chunk against the original text, then checks each citation against both the retrieval log and its source. Slices are zero-based and half-open. A byte slice must decode cleanly. There is no whitespace or Unicode normalization.

```python
import json
from pathlib import Path
from citespanlock import audit

bundle = json.loads(Path("examples/broken.json").read_text(encoding="utf-8"))
row = audit(bundle)["citations"][0]
assert row["issues"] == ["chunk_revision_mismatch", "quote_mismatch"]
```

After installing the project in CI, add this step. Replace the control with your own input when auditing a real run.

```yaml
- name: Check CiteSpanLock control
  run: python -m citespanlock examples/safe.json --summary
```

### Inspect a shifted quote

Pass `locate=True` to `audit(bundle)` or add `--locate`. Each failed citation gains `candidates` (chunk ID, start, end) and `truncated`. Search uses the declared document and revision, unique retrieved chunk IDs in retrieval order and exact, overlapping matches within each chunk. Separate chunks may expose the same span. The limit is five candidates per citation. A trailing `+` on the summary count signals omitted matches. Empty quotes have no candidates. Offsets stay in the input unit and no text is copied into the report.

## Data contract

| Field | Contract |
|---|---|
| `documents` | Unique `(id, revision)` pairs with the exact `text`. |
| `chunks, retrieved` | Chunks name `id, doc, revision, start, end` and optional exact `text`. Retrieval lists known chunk IDs. |
| `citations` | Nonempty list with unique `id`, `chunk`, `doc`, `revision`, `start`, `end` and `quote`. |
| `offset_unit` | `codepoint` by default, or `utf8_byte`. The unit applies to the entire bundle. |
| `issues` | Reports each failed check in citation order. Invalid source chunks invalidate the input. |

First `citations` record from the failing report

```json
{
  "citation": "cite1",
  "chunk": "c1",
  "issues": [
    "chunk_revision_mismatch",
    "quote_mismatch"
  ]
}
```

## CLI reference

| Argument | Behavior |
|---|---|
| `bundle` | UTF-8 JSON file up to 16,000,000 bytes. Rejects duplicate keys and nonfinite numbers. |
| `--locate` | Include candidate spans for findings without changing pass/fail. |
| `--summary` | Print a one-line verdict and counts. |
| `--json` | Print the full report. This is the default. |
| `--version` | Show the release version. |
| `-h, --help` | List options and usage. |

| Exit | Meaning |
|---|---|
| `0` | Control passed or the requested help or version was displayed. |
| `1` | A valid run produced findings. |
| `2` | Invalid arguments, data or input file. |

## Scope and limits

Exact provenance says where the words came from. Readers still need to evaluate the source and decide whether the passage supports the claim.

[OWASP citation integrity](https://github.com/OWASP/AISVS/blob/main/1.0/research/chapters/C07-Model-Behavior/C07-04-Source-Attribution-Citation-Integrity.md)

## Development and verification

Use a fresh environment and a clean `dist/` directory. [CI](.github/workflows/ci.yml) covers Python 3.11 and 3.12 on Linux, Windows and macOS.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python tools/check_release.py --install
python -m unittest discover -s tests -v
```

The [release check](tools/check_release.py) runs the installed command from a temporary directory. To regenerate the original plot separately, install `matplotlib` and run `python assets/render_demo.py`. This writes `demo.png` and `fixture-chart.svg` under `assets/`.

[Changelog](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/CiteSpanLock/actions/workflows/ci.yml)

## License

[0BSD](LICENSE)
