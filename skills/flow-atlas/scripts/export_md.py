#!/usr/bin/env python3
"""
Export a flow-spec.json into a standalone Markdown documentation bundle:
- INDEX.md overview linking all synthesis pages and atomic entity pages
- entities/<slug>.md atomic entity pages (one canonical entity per file)
- Topic synthesis pages (configs, transforms, IDs/enums, services & flows, core logic)
  cross-linking atomic entities via standard Markdown links (default) or [[wikilinks]].

Usage:
  python3 export_md.py <spec.json> <output_dir> [--prefix <slug>] [--link-style md|wiki]
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path


def kebab_slug(name: str) -> str:
    base = name.split("(")[0].strip()
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", base)
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "item"


def default_prefix(spec_path: Path) -> str:
    name = spec_path.name
    for suffix in (".spec.json", ".json"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    return kebab_slug(name) or "flow"


def yaml_list(items: list[str]) -> str:
    clean = [str(x).strip() for x in items if str(x).strip()]
    if not clean:
        return "[]"
    return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in clean) + "]"


def build_frontmatter(title: str, page_type: str, tags: list[str], desc: str, aliases: list[str] | None = None) -> str:
    today = date.today().isoformat()
    lines = [
        "---",
        f"title: {json.dumps(title, ensure_ascii=False)}",
        f"type: {page_type}",
        f"date: {today}",
        f"description: {json.dumps(desc[:140], ensure_ascii=False)}",
        f"tags: {yaml_list(tags)}",
    ]
    if aliases:
        lines.append(f"aliases: {yaml_list(aliases)}")
    lines.append("---\n")
    return "\n".join(lines)


def linkify_entities(text: str, entity_links: dict[str, str], link_style: str = "md") -> str:
    if not text or not entity_links:
        return text
    keys = sorted(entity_links.keys(), key=len, reverse=True)
    pat = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(k) for k in keys) + r")(?![A-Za-z0-9_])")
    if link_style == "wiki":
        return pat.sub(lambda m: f"[[{entity_links[m.group(1)].removesuffix('.md')}|{m.group(1)}]]", text)
    return pat.sub(lambda m: f"[{m.group(1)}]({entity_links[m.group(1)]})", text)


def md_cell(val: object) -> str:
    return str(val or "").replace("\n", " ").replace("|", "\\|").strip()


def format_flow_md(
    flow: list,
    entity_links: dict[str, str],
    link_style: str,
    concepts_by_id: dict[str, dict] | None = None,
    configs_store: dict[str, dict] | None = None,
) -> list[str]:
    """Render flat string and structured nested {depth, tag, text, uses, sample} flow lists."""
    out: list[str] = []
    top_idx = 0
    concepts_by_id = concepts_by_id or {}
    configs_store = configs_store or {}
    for step in flow or []:
        if isinstance(step, str):
            top_idx += 1
            out.append(f"{top_idx}. {linkify_entities(step, entity_links, link_style)}")
        elif isinstance(step, dict):
            depth = max(0, min(3, int(step.get("depth", 0))))
            tag = f"**[{step['tag']}]** " if step.get("tag") else ""
            text = linkify_entities(str(step.get("text", "")), entity_links, link_style)
            if depth == 0:
                top_idx += 1
                out.append(f"{top_idx}. {tag}{text}")
            else:
                indent = "  " * depth
                out.append(f"{indent}- {tag}{text}")
            uses = step.get("uses")
            if isinstance(uses, list) and uses:
                indent = "  " * (depth + 1)
                for u in uses:
                    if not isinstance(u, dict):
                        continue
                    ukind = str(u.get("kind", "")).strip()
                    uref = str(u.get("ref", "")).strip()
                    uop = str(u.get("op", "")).strip() or "引用"
                    unote = linkify_entities(str(u.get("note", "")).strip(), entity_links, link_style)
                    ref_label = uref
                    if ukind in ("entity", "enum") and uref in concepts_by_id:
                        cname = concepts_by_id[uref].get("name", uref)
                        ref_label = linkify_entities(cname, entity_links, link_style) if ukind == "entity" else f"`{cname}`"
                    elif ukind == "config":
                        if uref in concepts_by_id:
                            ref_label = f"`{concepts_by_id[uref].get('name', uref)}`"
                        elif uref in configs_store:
                            ref_label = f"`{configs_store[uref].get('title', uref)}`"
                        else:
                            ref_label = f"`{uref}`"
                    else:
                        ref_label = f"`{uref}`"
                    suffix = f"：{unote}" if unote else ""
                    out.append(f"{indent}- `[{uop}]` {ref_label}{suffix}")
            sample = step.get("sample")
            if isinstance(sample, dict) and sample.get("blocks"):
                indent = "  " * (depth + 1)
                if sample.get("title"):
                    out.append(f"{indent}- 数据样例：{sample['title']}")
                for blk in sample["blocks"]:
                    out.append(f"{indent}  - **{blk.get('label', '')}**")
                    out.append("```text")
                    out.append(str(blk.get("code", "")))
                    out.append("```")
    return out


def export_bundle(spec_path: Path, out_dir: Path, prefix: str | None = None, link_style: str = "md", quiet: bool = False) -> dict:
    slug_prefix = kebab_slug(prefix) if prefix else default_prefix(spec_path)

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    meta = spec.get("meta", {})
    title = meta.get("title", "Flow Atlas")
    subtitle = meta.get("subtitle", "")
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    services = spec.get("services", [])
    concepts = spec.get("concepts", [])
    concepts_by_id = {c["id"]: c for c in concepts if c.get("id")}
    configs_store = spec.get("configs", {}) or {}
    nodes_by_id = {n["id"]: n for n in nodes}

    out_dir.mkdir(parents=True, exist_ok=True)
    entities_dir = out_dir / "entities"

    entities = [c for c in concepts if c.get("cat") == "entity"]
    entity_links: dict[str, str] = {}
    for ent in entities:
        slug = kebab_slug(ent["name"])
        entity_links[ent["name"]] = f"entities/{slug}.md"

    base_tags = ["flow-atlas", slug_prefix]
    entity_entries: list[tuple[str, str, str]] = []
    synthesis_entries: list[tuple[str, str]] = []

    # 1. Atomic entity pages
    if entities:
        entities_dir.mkdir(parents=True, exist_ok=True)
    for ent in entities:
        slug = kebab_slug(ent["name"])
        rel_path = f"entities/{slug}.md"
        aliases = [a.strip() for a in re.split(r"[/·,]", ent.get("alias", "")) if a.strip()]
        fm = build_frontmatter(ent["name"], "entity", base_tags + ["entity"], ent.get("desc", ent["name"]), aliases)
        rel_nodes = [
            f"- `{nodes_by_id[nid]['entity']}`（{nodes_by_id[nid].get('name', '')}）"
            for nid in ent.get("nodes", [])
            if nid in nodes_by_id
        ]
        body = [
            fm,
            f"# {ent['name']}\n",
        ]
        if ent.get("plain"):
            body.append(f"> **大白话**：{ent['plain']}\n")
        body.extend([
            f"## 核心定义\n\n{ent.get('desc', '')}\n",
            f"## 事实源与代码位置\n\n- **来源**：`{ent.get('source', '待核实')}`",
            f"- **别名**：`{ent.get('alias', '-')}`\n",
        ])
        if ent.get("storage"):
            st_lines = [
                "## 保存位置\n",
                "| 存储层 | 位置 | 主键 / 索引键 | 同步 / 生命周期 |",
                "|---|---|---|---|",
            ]
            for st in ent["storage"]:
                if isinstance(st, dict):
                    st_lines.append(
                        f"| {md_cell(st.get('layer', '-'))} | `{md_cell(st.get('location', '-'))}` | `{md_cell(st.get('pk', '-'))}` | {md_cell(st.get('sync', '-'))} |"
                    )
            body.append("\n".join(st_lines) + "\n")
        if ent.get("fields"):
            fld_lines = [
                "## 核心字段\n",
                "| 字段 | 类型 | 说明 |",
                "|---|---|---|",
            ]
            for row in ent["fields"]:
                if isinstance(row, list) and len(row) >= 2:
                    f_name = md_cell(row[0])
                    f_type = md_cell(row[1])
                    f_desc = md_cell(row[2] if len(row) > 2 else "")
                    fld_lines.append(f"| `{f_name}` | `{f_type}` | {f_desc} |")
            body.append("\n".join(fld_lines) + "\n")
        if ent.get("code"):
            body.append(f"## 结构定义\n\n```\n{ent['code']}\n```\n")
        if rel_nodes:
            body.append("## 涉及流程环节\n\n" + "\n".join(rel_nodes) + "\n")
        (out_dir / rel_path).write_text("\n".join(body), encoding="utf-8")
        entity_entries.append((ent["name"], rel_path, ent.get("plain") or ent.get("desc", "")))

    def write_synthesis(slug: str, page_title: str, sections: list[str], extra_tags: list[str]) -> None:
        fname = f"{slug}.md"
        fm = build_frontmatter(page_title, "synthesis", base_tags + extra_tags, f"{title}：{page_title}")
        (out_dir / fname).write_text(fm + f"\n# {page_title}\n\n" + "\n".join(sections), encoding="utf-8")
        synthesis_entries.append((page_title, fname))

    # 2. Configs catalog synthesis
    configs = [c for c in concepts if c.get("cat") == "config"]
    if configs:
        secs = []
        for cfg in configs:
            secs.append(f"## {cfg['name']}\n")
            if cfg.get("plain"):
                secs.append(f"> **大白话**：{cfg['plain']}\n")
            secs.append(f"- **存放位置**：`{cfg.get('source', '待核实')}`")
            if cfg.get("alias"):
                secs.append(f"- **别名**：`{cfg['alias']}`")
            secs.append(f"- **说明**：{linkify_entities(cfg.get('desc', ''), entity_links, link_style)}\n")
            refs = ([cfg["configRef"]] if cfg.get("configRef") else []) + list(cfg.get("configRefs") or [])
            for rk in refs:
                entry = configs_store.get(rk)
                if entry and entry.get("content"):
                    lang = entry.get("format") or "json"
                    secs.append(f"<details><summary>{entry.get('title', rk)}</summary>\n\n```{lang}\n{entry['content']}\n```\n\n</details>\n")
            if cfg.get("code"):
                secs.append(f"<details><summary>{cfg['name']} 完整配置</summary>\n\n```json\n{cfg['code']}\n```\n\n</details>\n")
        write_synthesis(f"{slug_prefix}-configs-catalog", f"{title}：配置存放与数据样例总览", secs, ["config"])

    # 3. Transforms & mappings synthesis
    transforms = [c for c in concepts if c.get("cat") == "transform"]
    if transforms:
        secs = []
        for tr in transforms:
            secs.append(f"## {tr['name']}\n")
            if tr.get("fromTo"):
                secs.append(f"- **转换路径**：`{tr['fromTo']}`")
            if tr.get("source"):
                secs.append(f"- **代码/规则位置**：`{tr['source']}`")
            if tr.get("why"):
                secs.append(f"- **演进背景**：{linkify_entities(tr['why'], entity_links, link_style)}")
            secs.append(f"- **规则说明**：{linkify_entities(tr.get('desc', ''), entity_links, link_style)}\n")
            if tr.get("code"):
                secs.append(f"```\n{tr['code']}\n```\n")
        write_synthesis(f"{slug_prefix}-protocol-transforms", f"{title}：协议与架构转换清单", secs, ["transform"])

    # 4. IDs & Enums reference
    ids_list = [c for c in concepts if c.get("cat") == "id"]
    enums_list = [c for c in concepts if c.get("cat") == "enum"]
    if ids_list or enums_list:
        secs = []
        if ids_list:
            secs.append("## 核心 ID 谱系\n\n| ID | 别名 | 来源 | 说明 |\n|---|---|---|---|")
            for x in ids_list:
                secs.append(f"| `{x['name']}` | `{x.get('alias', '-')}` | `{x.get('source', '-')}` | {linkify_entities(x.get('desc', ''), entity_links, link_style)} |")
            secs.append("")
        if enums_list:
            secs.append("## 枚举字典\n")
            for en in enums_list:
                secs.append(f"### {en['name']}\n\n- **来源**：`{en.get('source', '-')}`\n- **说明**：{linkify_entities(en.get('desc', ''), entity_links, link_style)}\n")
                if en.get("values"):
                    secs.append("| 取值 | 名称 | 说明 |\n|---|---|---|")
                    for v in en["values"]:
                        secs.append(f"| `{v[0]}` | {v[1]} | {v[2]} |")
                    secs.append("")
        write_synthesis(f"{slug_prefix}-ids-and-enums", f"{title}：核心 ID 与枚举字典", secs, ["id", "enum"])

    # 5. Services, node flows & end-to-end edge transitions
    nodes_with_flow = [n for n in nodes if n.get("flow") or n.get("pseudocode")]
    if services or nodes_with_flow or edges:
        secs = []
        if services:
            secs.append("## 服务与模块边界\n")
            for s in services:
                secs.append(f"### {s['name']}（{s.get('tag', '')}）\n")
                if s.get("repo"):
                    secs.append(f"- **代码仓/模块**：`{s['repo']}`")
                if s.get("desc"):
                    secs.append(f"- **职责**：{linkify_entities(s['desc'], entity_links, link_style)}")
                if s.get("files"):
                    secs.append("- **关键文件**：" + " · ".join(f"`{f}`" for f in s["files"]))
                secs.append("")
        if nodes_with_flow:
            secs.append("## 核心节点处理步骤\n")
            for n in nodes_with_flow:
                title_part = f"{n['entity']}（{n['name']}）" if n.get("name") else n["entity"]
                secs.append(f"### {title_part}\n")
                if n.get("plain"):
                    secs.append(f"> **大白话**：{linkify_entities(n['plain'], entity_links, link_style)}\n")
                if n.get("source"):
                    secs.append(f"- **实现位置**：`{n['source']}`")
                if n.get("inputs"):
                    secs.append(f"- **上游输入**：{linkify_entities(n['inputs'], entity_links, link_style)}")
                if n.get("outputs"):
                    secs.append(f"- **下游输出**：{linkify_entities(n['outputs'], entity_links, link_style)}")
                if n.get("flow"):
                    secs.append("")
                    secs.extend(format_flow_md(n["flow"], entity_links, link_style, concepts_by_id, configs_store))
                if n.get("pseudocode"):
                    secs.append(f"\n```text\n{n['pseudocode']}\n```")
                secs.append("")
        if edges:
            secs.append("## 关键链路转换步骤\n")
            for e in edges:
                if not e.get("flow") and not e.get("desc"):
                    continue
                secs.append(f"### {e.get('name', e['id'])}\n")
                if e.get("source"):
                    secs.append(f"- **实现位置**：`{e['source']}`")
                if e.get("flow"):
                    secs.extend(format_flow_md(e["flow"], entity_links, link_style, concepts_by_id, configs_store))
                elif e.get("desc"):
                    secs.append(linkify_entities(e["desc"], entity_links, link_style))
                if e.get("pseudocode"):
                    secs.append(f"\n```text\n{e['pseudocode']}\n```")
                secs.append("")
        write_synthesis(f"{slug_prefix}-services-and-flow", f"{title}：服务边界与端到端链路", secs, ["architecture"])

    # 6. Core logic explainers synthesis (if provided)
    logic_explainers = spec.get("logicExplainers") or []
    if logic_explainers:
        secs = []
        for exp in logic_explainers:
            secs.append(f"## {exp.get('tab', exp.get('id', '核心逻辑'))}\n")
            if exp.get("tldr"):
                secs.append(f"> {linkify_entities(exp['tldr'], entity_links, link_style)}\n")
            for st in exp.get("steps") or []:
                badge = st.get("badge", "•")
                secs.append(f"- **{badge} {st.get('title', '')}**：{linkify_entities(st.get('body', ''), entity_links, link_style)}")
            if exp.get("steps"):
                secs.append("")
            for demo in exp.get("demos") or []:
                secs.append(f"### {demo.get('title', '推演')}\n")
                tbl = demo.get("table")
                if tbl and tbl.get("headers"):
                    secs.append("| " + " | ".join(str(h) for h in tbl["headers"]) + " |")
                    secs.append("|" + "|".join("---" for _ in tbl["headers"]) + "|")
                    for row in tbl.get("rows") or []:
                        secs.append("| " + " | ".join(linkify_entities(str(c), entity_links, link_style) for c in row) + " |")
                    secs.append("")
                for box in demo.get("boxes") or []:
                    secs.append(f"- **{box.get('title', '')}**：{linkify_entities(box.get('body', ''), entity_links, link_style)}")
                    if box.get("code"):
                        secs.append(f"\n```text\n{box['code']}\n```")
                if demo.get("code"):
                    secs.append(f"\n```text\n{demo['code']}\n```")
                secs.append("")
            if exp.get("myths"):
                secs.append("### 常见误区纠偏\n")
                for m in exp["myths"]:
                    secs.append(f"- ❌ {m.get('no', '')} → ✅ **{m.get('yes', '')}**：{linkify_entities(m.get('detail', ''), entity_links, link_style)}")
                secs.append("")
        write_synthesis(f"{slug_prefix}-core-logic", f"{title}：核心逻辑解读", secs, ["core-logic"])

    # 7. INDEX.md overview
    index_fm = build_frontmatter(title, "index", base_tags + ["index"], subtitle or f"{title} 文档索引")
    index_lines = [index_fm, f"# {title}\n"]
    if subtitle:
        index_lines.append(f"{subtitle}\n")
    if synthesis_entries:
        index_lines.append("## 专题综合页\n")
        for page_title, fname in synthesis_entries:
            link = f"[[{fname.removesuffix('.md')}|{page_title}]]" if link_style == "wiki" else f"[{page_title}]({fname})"
            index_lines.append(f"- {link}")
        index_lines.append("")
    if entity_entries:
        index_lines.append("## 原子实体页\n\n| 实体 | 摘要 |\n|---|---|")
        for ent_name, rel_path, summary in entity_entries:
            link = f"[[{rel_path.removesuffix('.md')}|{ent_name}]]" if link_style == "wiki" else f"[{ent_name}]({rel_path})"
            clean_summary = str(summary).replace("\n", " ").replace("|", "\\|")
            index_lines.append(f"| {link} | {clean_summary} |")
        index_lines.append("")

    index_path = out_dir / "INDEX.md"
    index_path.write_text("\n".join(index_lines), encoding="utf-8")
    total_pages = len(entity_entries) + len(synthesis_entries) + 1
    if not quiet:
        print(f"Exported {total_pages} pages (INDEX.md + {len(entity_entries)} entities + {len(synthesis_entries)} synthesis) -> {out_dir}")
    return {"total_pages": total_pages, "entities": len(entity_entries), "synthesis": len(synthesis_entries)}


def main() -> None:
    ap = argparse.ArgumentParser(description="Export flow-spec.json to a standalone Markdown documentation bundle")
    ap.add_argument("spec", type=Path)
    ap.add_argument("output_dir", type=Path)
    ap.add_argument("--prefix", default=None, help="Optional lowercase kebab-case filename prefix (defaults to spec filename)")
    ap.add_argument("--link-style", choices=("md", "wiki"), default="md", help="Cross-link format: md (default) or wiki ([[...]])")
    args = ap.parse_args()
    export_bundle(args.spec, args.output_dir, args.prefix, args.link_style)


if __name__ == "__main__":
    main()
