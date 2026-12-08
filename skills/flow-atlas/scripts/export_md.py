#!/usr/bin/env python3
"""
Export a flow-spec.json into a Karpathy-aligned Markdown knowledge bundle + ingest manifest:
- Independent atomic `entity` pages (one canonical proper noun per file)
- Domain `synthesis` / `comparison` pages (flows, configs, transforms, IDs/enums, services)
  cross-linking atomic entities via [[wikilink]]
- Symmetric knowledge-domain pyramid `archive_folder` + `target_path` (2-4 levels)
  with content nature ("knowledge") stored in `tags` rather than directory roots.

Usage:
  python3 export_md.py <spec.json> <output_dir> --domain <domain/subdomain> [--space default] [--mode direct|full]
"""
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
        "confidence: medium",
    ]
    if aliases:
        lines.append(f"aliases: {yaml_list(aliases)}")
    lines.append("---\n")
    return "\n".join(lines)


def linkify_entities(text: str, entity_links: dict[str, str]) -> str:
    if not text or not entity_links:
        return text
    keys = sorted(entity_links.keys(), key=len, reverse=True)
    pat = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(k) for k in keys) + r")(?![A-Za-z0-9_])")
    return pat.sub(lambda m: f"[[{entity_links[m.group(1)]}|{m.group(1)}]]", text)




def format_flow_md(flow: list, entity_links: dict[str, str]) -> list[str]:
    """Render both flat string and structured nested {depth, tag, text, sample} flow lists."""
    out: list[str] = []
    top_idx = 0
    for step in flow or []:
        if isinstance(step, str):
            top_idx += 1
            out.append(f"{top_idx}. {linkify_entities(step, entity_links)}")
        elif isinstance(step, dict):
            depth = max(0, min(3, int(step.get("depth", 0))))
            tag = f"**[{step['tag']}]** " if step.get("tag") else ""
            text = linkify_entities(str(step.get("text", "")), entity_links)
            if depth == 0:
                top_idx += 1
                out.append(f"{top_idx}. {tag}{text}")
            else:
                indent = "  " * depth
                out.append(f"{indent}- {tag}{text}")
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


def export_bundle(spec_path: Path, out_dir: Path, domain: str, space_id: str, mode: str) -> None:
    domain = domain.strip().strip("/")
    parts = domain.split("/")
    if not (2 <= len(parts) <= 4) or not all(re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", p) for p in parts):
        raise ValueError(f"--domain must be a 2-4 level lowercase kebab-case path, got: {domain}")

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    meta = spec.get("meta", {})
    title = meta.get("title", "Flow Atlas")
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    services = spec.get("services", [])
    concepts = spec.get("concepts", [])
    configs_store = spec.get("configs", {}) or {}
    nodes_by_id = {n["id"]: n for n in nodes}

    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []
    entity_links: dict[str, str] = {}

    entities = [c for c in concepts if c.get("cat") == "entity"]
    for ent in entities:
        slug = kebab_slug(ent["name"])
        entity_links[ent["name"]] = f"{domain}/{slug}"

    base_tags = ["knowledge", parts[-1]]

    # 1. Atomic entity pages
    for ent in entities:
        slug = kebab_slug(ent["name"])
        fname = f"entity-{slug}.md"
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
        if ent.get("code"):
            body.append(f"## 结构定义\n\n```\n{ent['code']}\n```\n")
        if rel_nodes:
            body.append("## 涉及流程环节\n\n" + "\n".join(rel_nodes) + "\n")
        fpath = out_dir / fname
        fpath.write_text("\n".join(body), encoding="utf-8")
        item = {
            "space_id": space_id,
            "file": str(fpath.resolve()),
            "filename": f"{slug}.md",
            "title": ent["name"],
            "archive_folder": domain,
            "mode": mode,
            "page_type": "entity",
            "tags": base_tags + ["entity"],
        }
        if mode == "direct":
            item["target_path"] = f"wiki/{domain}/{slug}.md"
            item["on_conflict"] = "update"
        else:
            item["hints"] = {"page_type": "entity", "target_folder": domain, "tags": base_tags + ["entity"]}
        manifest.append(item)

    def write_synthesis(slug: str, page_title: str, page_type: str, sections: list[str], extra_tags: list[str], sub_folder: str = ""):
        folder = f"{domain}/{sub_folder}".strip("/") if sub_folder else domain
        fname = f"{slug}.md"
        fm = build_frontmatter(page_title, page_type, base_tags + extra_tags, f"{title}：{page_title}")
        fpath = out_dir / fname
        fpath.write_text(fm + f"\n# {page_title}\n\n" + "\n".join(sections), encoding="utf-8")
        item = {
            "space_id": space_id,
            "file": str(fpath.resolve()),
            "filename": fname,
            "title": page_title,
            "archive_folder": folder,
            "mode": mode,
            "page_type": page_type,
            "tags": base_tags + extra_tags,
        }
        if mode == "direct":
            item["target_path"] = f"wiki/{folder}/{fname}"
            item["on_conflict"] = "update"
        else:
            item["hints"] = {"page_type": page_type, "target_folder": folder, "tags": base_tags + extra_tags}
        manifest.append(item)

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
            secs.append(f"- **说明**：{linkify_entities(cfg.get('desc', ''), entity_links)}\n")
            refs = ([cfg["configRef"]] if cfg.get("configRef") else []) + list(cfg.get("configRefs") or [])
            for rk in refs:
                entry = configs_store.get(rk)
                if entry and entry.get("content"):
                    lang = entry.get("format") or "json"
                    secs.append(f"<details><summary>{entry.get('title', rk)}</summary>\n\n```{lang}\n{entry['content']}\n```\n\n</details>\n")
            if cfg.get("code"):
                secs.append(f"<details><summary>{cfg['name']} 完整配置</summary>\n\n```json\n{cfg['code']}\n```\n\n</details>\n")
        write_synthesis(f"{parts[-1]}-configs-catalog", f"{title}：配置存放与数据样例总览", "synthesis", secs, ["config"])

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
                secs.append(f"- **演进背景**：{linkify_entities(tr['why'], entity_links)}")
            secs.append(f"- **规则说明**：{linkify_entities(tr.get('desc', ''), entity_links)}\n")
            if tr.get("code"):
                secs.append(f"```\n{tr['code']}\n```\n")
        write_synthesis(f"{parts[-1]}-protocol-transforms", f"{title}：协议与架构转换清单", "synthesis", secs, ["transform"])

    # 4. IDs & Enums reference
    ids_list = [c for c in concepts if c.get("cat") == "id"]
    enums_list = [c for c in concepts if c.get("cat") == "enum"]
    if ids_list or enums_list:
        secs = []
        if ids_list:
            secs.append("## 核心 ID 谱系\n\n| ID | 别名 | 来源 | 说明 |\n|---|---|---|---|")
            for x in ids_list:
                secs.append(f"| `{x['name']}` | `{x.get('alias', '-')}` | `{x.get('source', '-')}` | {linkify_entities(x.get('desc', ''), entity_links)} |")
            secs.append("")
        if enums_list:
            secs.append("## 枚举字典\n")
            for en in enums_list:
                secs.append(f"### {en['name']}\n\n- **来源**：`{en.get('source', '-')}`\n- **说明**：{linkify_entities(en.get('desc', ''), entity_links)}\n")
                if en.get("values"):
                    secs.append("| 取值 | 名称 | 说明 |\n|---|---|---|")
                    for v in en["values"]:
                        secs.append(f"| `{v[0]}` | {v[1]} | {v[2]} |")
                    secs.append("")
        write_synthesis(f"{parts[-1]}-ids-and-enums", f"{title}：核心 ID 与枚举字典", "synthesis", secs, ["id", "enum"])

    # 5. Services & end-to-end edge transitions
    if services or edges:
        secs = []
        if services:
            secs.append("## 服务与模块边界\n")
            for s in services:
                secs.append(f"### {s['name']}（{s.get('tag', '')}）\n")
                if s.get("repo"):
                    secs.append(f"- **代码仓/模块**：`{s['repo']}`")
                if s.get("desc"):
                    secs.append(f"- **职责**：{linkify_entities(s['desc'], entity_links)}")
                if s.get("files"):
                    secs.append("- **关键文件**：" + " · ".join(f"`{f}`" for f in s["files"]))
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
                    secs.extend(format_flow_md(e["flow"], entity_links))
                elif e.get("desc"):
                    secs.append(linkify_entities(e["desc"], entity_links))
                if e.get("pseudocode"):
                    secs.append(f"\n```text\n{e['pseudocode']}\n```")
                secs.append("")
        write_synthesis(f"{parts[-1]}-services-and-flow", f"{title}：服务边界与端到端链路", "synthesis", secs, ["architecture"])

    # 6. Core logic explainers synthesis (if provided)
    logic_explainers = spec.get("logicExplainers") or []
    if logic_explainers:
        secs = []
        for exp in logic_explainers:
            secs.append(f"## {exp.get('tab', exp.get('id', '核心逻辑'))}\n")
            if exp.get("tldr"):
                secs.append(f"> {linkify_entities(exp['tldr'], entity_links)}\n")
            for st in exp.get("steps") or []:
                badge = st.get("badge", "•")
                secs.append(f"- **{badge} {st.get('title', '')}**：{linkify_entities(st.get('body', ''), entity_links)}")
            if exp.get("steps"):
                secs.append("")
            for demo in exp.get("demos") or []:
                secs.append(f"### {demo.get('title', '推演')}\n")
                tbl = demo.get("table")
                if tbl and tbl.get("headers"):
                    secs.append("| " + " | ".join(str(h) for h in tbl["headers"]) + " |")
                    secs.append("|" + "|".join("---" for _ in tbl["headers"]) + "|")
                    for row in tbl.get("rows") or []:
                        secs.append("| " + " | ".join(linkify_entities(str(c), entity_links) for c in row) + " |")
                    secs.append("")
                for box in demo.get("boxes") or []:
                    secs.append(f"- **{box.get('title', '')}**：{linkify_entities(box.get('body', ''), entity_links)}")
                    if box.get("code"):
                        secs.append(f"\n```text\n{box['code']}\n```")
                if demo.get("code"):
                    secs.append(f"\n```text\n{demo['code']}\n```")
                secs.append("")
            if exp.get("myths"):
                secs.append("### 常见误区纠偏\n")
                for m in exp["myths"]:
                    secs.append(f"- ❌ {m.get('no', '')} → ✅ **{m.get('yes', '')}**：{linkify_entities(m.get('detail', ''), entity_links)}")
                secs.append("")
        write_synthesis(f"{parts[-1]}-core-logic", f"{title}：核心逻辑解读", "synthesis", secs, ["core-logic"])

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported {len(manifest)} pages ({len(entities)} atomic entities + {len(manifest) - len(entities)} synthesis) -> {manifest_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Export flow-spec.json to Markdown knowledge bundle + manifest.json")
    ap.add_argument("spec", type=Path)
    ap.add_argument("output_dir", type=Path)
    ap.add_argument("--domain", required=True, help="2-4 level lowercase kebab-case knowledge domain path, e.g. payments/checkout")
    ap.add_argument("--space", default="default", help="Target knowledge space_id (default: default)")
    ap.add_argument("--mode", choices=("direct", "full"), default="direct", help="Ingest mode in manifest (default: direct)")
    args = ap.parse_args()
    export_bundle(args.spec, args.output_dir, args.domain, args.space, args.mode)


if __name__ == "__main__":
    main()
