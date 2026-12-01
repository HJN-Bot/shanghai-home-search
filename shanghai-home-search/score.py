#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 weights.yaml 和 data/community_scores.csv，给候选小区加权排序。

只用 Python 标准库。在本目录运行：

    python3 score.py
    python3 score.py --who proposed
    python3 score.py --who her
    python3 score.py --who him
    python3 score.py --csv data/rank.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
YEAR_RE = re.compile(r"(19|20)\d{2}")


def load_simple_yaml(path: Path) -> dict:
    """读取本项目用到的那一小子集 YAML（标量、字符串列表、字典列表）。"""
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    root: dict = {}
    stack = [(0, root)]
    i = 0
    while i < len(raw_lines):
        raw = raw_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()
        while stack and indent < stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if content.startswith("- "):
            item_body = content[2:]
            if not isinstance(parent, list):
                raise ValueError(f"{path}: 缩进 {indent} 处出现列表项，但上层不是列表")
            if ":" in item_body:
                k, v = _split_kv(item_body)
                item = {k: _parse_scalar(v)}
                parent.append(item)
                stack.append((indent + 2, item))
            else:
                parent.append(_parse_scalar(item_body))
            i += 1
            continue
        key, val = _split_kv(content)
        if val == "" or val is None:
            # 看下一行决定是嵌套还是空值
            nxt = _next_content(raw_lines, i + 1)
            if nxt is not None:
                nindent, ncontent = nxt
                if nindent > indent:
                    child: list | dict = [] if ncontent.startswith("- ") else {}
                    parent[key] = child
                    stack.append((nindent, child))
                    i += 1
                    continue
            parent[key] = None
        else:
            parent[key] = _parse_scalar(val)
        i += 1
    return root


def _next_content(lines, start):
    j = start
    while j < len(lines):
        s = lines[j]
        if s.strip() and not s.lstrip().startswith("#"):
            return len(s) - len(s.lstrip(" ")), s.strip()
        j += 1
    return None


def _split_kv(text: str):
    if ":" not in text:
        raise ValueError(f"无法解析为 key: value：{text}")
    k, v = text.split(":", 1)
    return k.strip(), v.strip()


def _parse_scalar(text: str):
    if text == "" or text is None:
        return None
    if text in {"true", "True", "yes"}:
        return True
    if text in {"false", "False", "no"}:
        return False
    if text in {"null", "None", "~"}:
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
        return text[1:-1]
    return text


def years_in(text: str) -> list[int]:
    return [int(m.group(0)) for m in YEAR_RE.finditer(text or "")]


def load_weights(path: Path, who: str) -> tuple[list[dict], dict]:
    data = load_simple_yaml(path)
    factors = data.get("factors") or []
    picked = []
    for f in factors:
        if who == "proposed":
            w = f.get("weight")
        elif who == "her":
            w = f.get("her_weight")
        elif who == "him":
            w = f.get("his_weight")
        else:
            raise SystemExit(f"未知的 --who {who}")
        if w is None or w == "":
            if who != "proposed":
                raise SystemExit(
                    f"weights.yaml 里「{f.get('name') or f.get('id')}」的 "
                    f"{'her_weight' if who == 'her' else 'his_weight'} 还是空的，请先和对方一起填。"
                )
            raise SystemExit(f"建议权重缺失：{f}")
        try:
            w = float(w)
        except (TypeError, ValueError):
            raise SystemExit(f"权重不是数字：{f}") from None
        picked.append({"id": f["id"], "name": f["name"], "weight": w})
    total = sum(x["weight"] for x in picked)
    if abs(total - 100) > 0.05:
        print(f"提醒：当前权重合计 {total}，不是 100。仍按原值计算，但建议改回 100。", file=sys.stderr)
    return picked, data


def hard_status(community: dict, cfg: dict) -> tuple[str, str]:
    """返回 (pass|fail|pending, 原因)。pending 仍可进入排名，但会标注。"""
    notes = community.get("notes") or ""
    area = community.get("area") or ""
    district = community.get("district") or ""
    place = f"{district} {area}"
    reasons = []

    exclude_areas = cfg.get("exclude_areas") or []
    hit_excl = [a for a in exclude_areas if a and a in place]
    if hit_excl:
        return "fail", "位于已确认排除的板块（" + "、".join(hit_excl) + "）"

    years = years_in(community.get("completion_year") or "")
    year_min = cfg.get("year_hard_min") or 2008
    if years and min(years) < int(year_min):
        reasons.append(f"竣工年份按保守口径为 {min(years)} 年，低于 {year_min} 年硬下限")

    if "状态:已排除" in notes.replace(" ", "") or "状态：已排除" in notes:
        reasons.append("小区在候选池中已标为已排除")

    if reasons:
        return "fail", "；".join(reasons)

    pending_areas = cfg.get("pending_areas") or []
    hit_pend = [a for a in pending_areas if a and a in place]
    if hit_pend:
        return "pending", "板块尚未决定是否纳入（" + "、".join(hit_pend) + "）"
    return "pass", ""


def load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def to_score(raw):
    if raw is None:
        return None
    text = str(raw).strip()
    if text == "":
        return None
    try:
        val = float(text)
    except ValueError:
        raise SystemExit(f"分值不是数字：{raw!r}") from None
    return val


def weighted_total(row: dict, factors: list[dict], scale: float, renormalize: bool):
    used = 0.0
    got = 0.0
    filled = []
    missing = []
    for f in factors:
        s = to_score(row.get(f["id"]))
        if s is None:
            missing.append(f["name"])
            continue
        if s < 0 or s > scale:
            raise SystemExit(f"{row.get('name')}: {f['name']} 的分 {s} 不在 0–{scale} 范围内")
        used += f["weight"]
        got += (s / scale) * f["weight"]
        filled.append(f["name"])
    if used == 0:
        return None, filled, missing
    if renormalize:
        total = got / used * 100.0
    else:
        total = got / sum(f["weight"] for f in factors) * 100.0
    return total, filled, missing


def fmt(n):
    if n is None:
        return "—"
    return f"{n:.1f}"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="给候选小区加权排序")
    p.add_argument("--communities", default=str(HERE / "data/communities.csv"))
    p.add_argument("--scores", default=str(HERE / "data/community_scores.csv"))
    p.add_argument("--weights", default=str(HERE / "weights.yaml"))
    p.add_argument("--who", choices=["proposed", "her", "him"], default="proposed",
                   help="用建议权重，或她/他填入的权重")
    p.add_argument("--csv", dest="out_csv", default="", help="把结果另存为 CSV")
    args = p.parse_args(argv)

    factors, cfg = load_weights(Path(args.weights), args.who)
    scale = float(cfg.get("scale") or 5)
    renormalize = bool(cfg.get("renormalize_missing") if cfg.get("renormalize_missing") is not None else True)
    min_solid = int(cfg.get("min_factors_for_solid_rank") or 3)

    communities = load_csv(Path(args.communities))
    scores = load_csv(Path(args.scores))
    by_name = {r["name"]: r for r in scores}
    if len(by_name) != len(scores):
        print("提醒：community_scores.csv 有重复的小区名，后出现的会覆盖先前的。", file=sys.stderr)

    unknown = [n for n in by_name if n not in {c["name"] for c in communities}]
    if unknown:
        print("提醒：打分表里有小区不在 communities.csv：", "；".join(unknown), file=sys.stderr)

    who_label = {"proposed": "建议权重", "her": "她的权重", "him": "他的权重"}[args.who]
    rows_out = []
    for c in communities:
        srow = by_name.get(c["name"], {})
        merged = dict(c)
        merged.update({k: srow.get(k, "") for k, _ in ((f["id"], f) for f in factors)})
        merged["score_notes"] = srow.get("notes", "")
        status, reason = hard_status(c, cfg)
        total, filled, missing = weighted_total(srow, factors, scale, renormalize)
        merged["hard_status"] = status
        merged["hard_reason"] = reason
        merged["total"] = total
        merged["filled_n"] = len(filled)
        merged["filled"] = filled
        merged["missing"] = missing
        merged["solid"] = bool(total is not None and len(filled) >= min_solid)
        rows_out.append(merged)

    ranked = [r for r in rows_out if r["hard_status"] != "fail" and r["total"] is not None]
    ranked.sort(key=lambda r: (-r["total"], -r["filled_n"], r["name"]))
    failed = [r for r in rows_out if r["hard_status"] == "fail"]
    unscored = [r for r in rows_out if r["hard_status"] != "fail" and r["total"] is None]

    print(f"上海买房候选小区加权排序（{who_label}，满分 100）")
    print("空分不参与计算，已按已打分项的权重重新归一。建议权重尚未经你们两人确认。")
    print(f"已打分少于 {min_solid} 项的，总分仅供参考。")
    print()
    print(f"{'名次':<4} {'总分':>6} {'覆盖':>6} {'硬筛':<8} {'小区':<28} {'板块':<16} {'年份':<16} 缺项")
    print("-" * 110)
    for i, r in enumerate(ranked, 1):
        tags = []
        if r["hard_status"] == "pending":
            tags.append("待定")
        if not r["solid"]:
            tags.append("参考")
        flag = "·".join(tags) if tags else "通过"
        cover = f"{r['filled_n']}/{len(factors)}"
        miss = "、".join(r["missing"]) if r["missing"] else "—"
        area = f"{r.get('district','')} {r.get('area','')}".strip()
        print(f"{i:<4} {fmt(r['total']):>6} {cover:>6} {flag:<8} {_clip(r['name'],28):<28} {_clip(area,16):<16} {_clip(r.get('completion_year',''),16):<16} {miss}")

    if failed:
        print()
        print("未通过硬筛（不进入排名）")
        print("-" * 110)
        for r in failed:
            print(f"  - {r['name']}：{r['hard_reason']}")

    if unscored:
        print()
        print("通过或待定、但还没有任何加权分")
        print("-" * 110)
        for r in unscored:
            print(f"  - {r['name']}")

    print()
    print("权重：")
    for f in factors:
        print(f"  - {f['name']} {f['weight']:g}")

    if args.out_csv:
        outp = Path(args.out_csv)
        fields = ["rank", "total", "filled_n", "hard_status", "hard_reason", "name",
                  "district", "area", "completion_year"] + [f["id"] for f in factors] + ["missing", "score_notes"]
        with outp.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for i, r in enumerate(ranked, 1):
                w.writerow({
                    "rank": i,
                    "total": f"{r['total']:.2f}" if r["total"] is not None else "",
                    "filled_n": r["filled_n"],
                    "hard_status": r["hard_status"],
                    "hard_reason": r["hard_reason"],
                    "name": r["name"],
                    "district": r.get("district", ""),
                    "area": r.get("area", ""),
                    "completion_year": r.get("completion_year", ""),
                    **{f["id"]: (by_name.get(r["name"]) or {}).get(f["id"], "") for f in factors},
                    "missing": "、".join(r["missing"]),
                    "score_notes": r.get("score_notes", ""),
                })
            for r in failed:
                w.writerow({
                    "rank": "",
                    "total": f"{r['total']:.2f}" if r["total"] is not None else "",
                    "filled_n": r["filled_n"],
                    "hard_status": r["hard_status"],
                    "hard_reason": r["hard_reason"],
                    "name": r["name"],
                    "district": r.get("district", ""),
                    "area": r.get("area", ""),
                    "completion_year": r.get("completion_year", ""),
                    **{f["id"]: (by_name.get(r["name"]) or {}).get(f["id"], "") for f in factors},
                    "missing": "、".join(r["missing"]),
                    "score_notes": r.get("score_notes", ""),
                })
        print(f"\n已写入 {outp}")
    return 0


def _clip(text, n):
    text = (text or "").replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


if __name__ == "__main__":
    sys.exit(main())
