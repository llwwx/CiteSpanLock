# CiteSpanLock

![Actual positive/negative fixture demo](assets/demo.png)

**Bind AI citations to exact retrieved source spans and immutable revision IDs.**

## Why
A citation may point to the right filename but the wrong revision or an unretrieved paragraph. Check the exact source slice, retrieval record and claimed quotation without calling another model.

```sh
python citespanlock.py examples/safe.json
python citespanlock.py examples/broken.json
```
Bundle: documents [{id,revision,text}], chunks [{id,doc,revision,start,end}], retrieved [chunk IDs], citations [{id,chunk,doc,revision,start,end,quote}]. All offsets are zero-based Python Unicode code points, half-open, from the original text; no normalization. Report false quote, wrong revision, out-of-window span or unavailable retrieval record. A passing citation is source provenance, not semantic entitlement or trustworthiness of the document. Related [OWASP citation integrity](https://github.com/OWASP/AISVS/blob/main/1.0/research/chapters/C07-Model-Behavior/C07-04-Source-Attribution-Citation-Integrity.md).

中文：RAG 引用必须来自真实检索到的文档版本、片段范围和原文。拒绝把相同文本从另一个未检索片段冒充证据，不判断论述本身是否正确。

## Development

Run `python -m unittest discover -s tests -v` from this directory. Install from this checkout with `python -m pip install .` to use `citespanlock`. Not a published registry package. License: 0BSD.

## Release example

Actual CLI output is saved in `examples/safe-report.json` and `examples/broken-report.json`. The demos deliberately exercise positive and negative cases; these are synthetic fixtures, not performance benchmarks. Both exit codes are tested.

GitHub Actions builds the sdist and wheel on Linux, macOS and Windows (Python 3.11/3.12), installs the wheel and verifies the console entry point outside the source tree. Hosted CI has not run yet. For a local release check, use a fresh virtual environment: install `build`, run `python -m build`, then `python tools/check_release.py --install` and the tests from the repository root.

## v0.2.0 improvements

Supports explicit offsets as Unicode code points (default) or UTF-8 bytes; rejects split multibyte characters. Optional captured chunk text must match the declared source slice exactly. 支持 UTF-8 字节位置和检索片段原文一致性。

### Regenerate the demonstration graphic

`python -m pip install matplotlib` then `python assets/render_demo.py`. The included PNG and editable SVG come from the saved local fixture reports, not invented benchmarks.
