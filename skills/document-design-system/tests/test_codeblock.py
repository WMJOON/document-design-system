"""CodeBlock: fenced blocks (e.g. Mermaid diagrams) survive Markdown <-> TTL."""
import _util  # noqa: F401  (puts scripts/ on sys.path)
from rdflib import Literal

from dds_lib.graph import DDS, merge, validate_graph
from dds_lib.markdown import parse, render
from dds_lib.model import component_kind

MD = """# 테스트 문서

## 흐름

설명 문단입니다.

```mermaid
flowchart LR
    A["가"] --> B["나"]

    B -- 다 --> C
```

```
plain code
```
"""


def _blocks(g):
    return [c for c in g.subjects(DDS.hasStructure, None) if component_kind(merge(g), c) == "CodeBlock"]


def test_codeblock_parse_language_and_blank_lines():
    g, _ = parse(MD, "cb")
    blocks = _blocks(g)
    assert len(blocks) == 2
    langs = {str(g.value(b, DDS.codeLanguage)) for b in blocks if g.value(b, DDS.codeLanguage) is not None}
    assert langs == {"mermaid"}
    texts = {str(g.value(b, DDS.hasContent)) for b in blocks}
    assert any("\n\n" in t for t in texts)  # blank line inside the fence is kept


def test_codeblock_roundtrip_and_shacl():
    g, doc = parse(MD, "cb")
    assert validate_graph(merge(g)).conforms
    md = render(merge(g), doc, annotate=False)
    assert "```mermaid\nflowchart LR" in md and "```\nplain code\n```" in md
    g2, doc2 = parse(render(merge(g), doc), "cb")
    assert render(merge(g2), doc2, annotate=False) == md


def test_codeblock_requires_content():
    g, _ = parse(MD, "cb")
    b = _blocks(g)[0]
    g.remove((b, DDS.hasContent, None))
    assert not validate_graph(merge(g)).conforms
