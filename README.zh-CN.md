<h1 align="center">CiteSpanLock</h1>

<p align="center"><strong>核对引文时，回到检索器当时读到的版本。</strong></p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/banner.zh-CN.svg" alt="同一句六字引文出现在检索窗口的偏移 1 和 9 处。" width="960"></p>

**一分钟核对错位引文**  ·  [检索记录](examples/shifted.json) 把“地表温度正常”的起点写成了 `0`。原文中这句话出现两次，都不从这里开始。在仓库根目录用 Python 3.10+ 运行。

```bash
python citespanlock.py examples/shifted.json --locate --summary
```

```text
REVIEW  citations=1  issues=1  candidates=2
```

退出码 `1` 表示仍需复核。去掉 `--summary` 即可查看候选区间 `[1, 7)` 和 `[9, 15)`。对照前后文再决定引用哪一处。

<p align="center"><img src="assets/badges.zh-CN.svg" alt="Python 3.10+ · 运行依赖 0 · 版本 0.2.1 · Ruff 0.17.8 · 许可 0BSD" width="531"></p>

[快速开始](#快速开始) · [集成方式](#集成方式) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [适用范围与限制](#适用范围与限制) · [开发与验证](#开发与验证)

## 为什么使用 CiteSpanLock

检索片段 `c1` 写的是“地表温度正常”。把引用版本从 `r1` 改成 `r2`，同样的偏移位置就变成“地表温度异常”。检查器会同时指出版本冲突和引文不符。

- 从检索到发表期间，原文被修订。
- 引文在文档中确实存在，但位于检索片段之外。
- 分词器导出 UTF-8 字节偏移，调用方却把它当字符位置。

![第 4 号字符从“正”改成“异”，温度状态发生变化。](assets/concept.zh-CN.svg)

## 快速开始

在仓库根目录运行，使用 Python 3.10+ · 仅需标准库。

```bash
python -m pip install .
citespanlock examples/safe.json --summary
python -m citespanlock examples/safe.json --json
```

下面直接运行源码中的反例，预期退出码为 `1`。去掉 `--summary` 即可获得完整 JSON 报告。

```bash
python citespanlock.py examples/broken.json --summary
```

![三次命令行核查分别对照原文、版本变化和偏移错位。](assets/demo.zh-CN.svg)

[通过报告](examples/safe-report.json) · [失败报告](examples/broken-report.json) · [原始图表](assets/demo.png)。对照案例使用合成数据。

## 集成方式

检查器按 `(id, revision)` 建立文档索引，先对照原文校验片段，再逐条核对检索记录和引文。区间从零开始，左闭右开。字节切片必须能完整解码，不会自动调整空白或做 Unicode 规范化。

```python
import json
from pathlib import Path
from citespanlock import audit

bundle = json.loads(Path("examples/broken.json").read_text(encoding="utf-8"))
row = audit(bundle)["citations"][0]
assert row["issues"] == ["chunk_revision_mismatch", "quote_mismatch"]
```

在 CI 安装项目后加入下列步骤。接入实际任务时，请改用自己的输入。

```yaml
- name: Check CiteSpanLock control
  run: python -m citespanlock examples/safe.json --summary
```

### 定位错位的引文

调用 `audit(bundle, locate=True)` 或加上 `--locate`。每个有问题的引用会增加 `candidates`（片段 ID、起点、终点）和 `truncated`。搜索仅限指定文档与版本，按检索顺序对片段 ID 去重，逐片段查找原文，包括重叠命中。不同片段可能覆盖同一处原文。每条引用最多显示 5 个候选位置，汇总数字末尾的 `+` 表示还有更多命中。空引文没有候选，偏移沿用输入单位，报告不复制原文。

## 输入与输出

| 字段 | 约束与含义 |
|---|---|
| `documents` | `(id, revision)` 唯一，`text` 保存完整原文。 |
| `chunks, retrieved` | 片段给出 `id, doc, revision, start, end`，可附原样 `text`。检索列表只能引用已有片段 ID。 |
| `citations` | 非空列表，含唯一 `id` 以及 `chunk, doc, revision, start, end, quote`。 |
| `offset_unit` | 默认 `codepoint`，也可选 `utf8_byte`，整份输入使用同一单位。 |
| `issues` | 按引文顺序列出每项问题。源片段本身无效时，整份输入报错。 |

失败报告中 `citations` 的第一项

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

## 命令行参考

| 参数 | 作用 |
|---|---|
| `bundle` | UTF-8 JSON 文件，最多 16,000,000 字节，拒绝重复键和非有限数。 |
| `--locate` | 给出待复核引用的候选位置，保留原有判定。 |
| `--summary` | 输出一行结论和统计量。 |
| `--json` | 输出完整报告，默认采用此格式。 |
| `--version` | 显示版本号。 |
| `-h, --help` | 查看参数和用法。 |

| 退出码 | 含义 |
|---|---|
| `0` | 检查通过，或成功显示帮助、版本。 |
| `1` | 运行完成并发现问题。 |
| `2` | 参数、数据或输入文件无效。 |

## 适用范围与限制

原样匹配只能确定出处。来源是否可靠、这段文字能否支持结论，仍需读者判断。

[OWASP citation integrity](https://github.com/OWASP/AISVS/blob/main/1.0/research/chapters/C07-Model-Behavior/C07-04-Source-Attribution-Citation-Integrity.md)

## 开发与验证

请在独立环境中运行，并确保 `dist/` 为空。[CI](.github/workflows/ci.yml) 覆盖 Linux、Windows 和 macOS 上的 Python 3.11、3.12。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python tools/check_release.py --install
python -m unittest discover -s tests -v
```

[发布检查](tools/check_release.py) 会在临时目录中调用安装后的命令。若要单独重新生成原始图表，安装 `matplotlib` 后运行 `python assets/render_demo.py`，结果为 `assets/` 下的 `demo.png` 与 `fixture-chart.svg`。

[变更记录](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/CiteSpanLock/actions/workflows/ci.yml)

## 许可证

[0BSD](LICENSE)
