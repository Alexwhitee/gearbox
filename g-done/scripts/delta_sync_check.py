#!/usr/bin/env python3
"""delta_sync_check.py — g-done 归档后核对 delta 已同步进主 spec.

对归档目录 `specs/<cap>/spec.md` 里的每条 delta，按名字核对 `openspec/specs/<cap>/spec.md`：
  ADDED / MODIFIED  主 spec 里恰好一条同名 Requirement（缺 = 漏同步；多 = 追加而非替换）
  REMOVED           主 spec 里已不存在
  RENAMED           旧名不存在、新名恰好一条
按相对路径和名字判定结构同步。正文差异单列，语义由执行者另行核对。
只在刚归档时有意义——之后的 change 合法地改名、删除都会让历史归档「不符」。

退出码：0 全部同步；1 有缺口（逐条打印）；2 用法错误或归档目录不可读。
零 delta 时用 mikefarah/yq 核对显式 skip_specs。
"""
import argparse
import difflib
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path

REQ_PREFIX = "### Requirement:"
SECTION_RE = re.compile(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\b")
RENAME_RE = re.compile(r"^-\s*(FROM|TO):\s*`?" + re.escape(REQ_PREFIX) + r"\s*(.+?)`?\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def _lines_outside_fences(lines):
    in_fence = False
    for index, line in enumerate(lines):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield index, line


def parse_delta(text):
    """→ {"ADDED": [...], "MODIFIED": [...], "REMOVED": [...], "RENAMED": [(from, to), ...]}"""
    out = {"ADDED": [], "MODIFIED": [], "REMOVED": [], "RENAMED": []}
    section = None
    pending_from = None
    for _, line in _lines_outside_fences(text.splitlines()):
        if line.startswith("## "):
            m = SECTION_RE.match(line)
            section = m.group(1) if m else None
            pending_from = None
            continue
        if section is None:
            continue
        if section == "RENAMED":
            m = RENAME_RE.match(line.strip())
            if not m:
                continue
            if m.group(1) == "FROM":
                pending_from = m.group(2).strip()
            elif pending_from is not None:
                out["RENAMED"].append((pending_from, m.group(2).strip()))
                pending_from = None
        elif line.startswith(REQ_PREFIX):
            out[section].append(line[len(REQ_PREFIX):].strip())
    return out


def requirement_bodies(text):
    """只用围栏外标题分段，正文保留代码示例。保留同名条目以便查重。"""
    lines = text.splitlines()
    bodies = {}
    start = name = None
    for index, line in _lines_outside_fences(lines + ["## "]):
        if not line.startswith(("## ", "### ")):
            continue
        if name is not None:
            bodies.setdefault(name, []).append("\n".join(lines[start:index]).strip())
        name = line[len(REQ_PREFIX):].strip() if line.startswith(REQ_PREFIX) else None
        start = index + 1
    return bodies


def check(archive_dir, specs_root, differences=None):
    """返回结构缺口。正文差异单列供审阅，不把逐字相同作为语义正确的判据。"""
    problems = []
    directory = archive_dir / "specs"
    files = []
    def fail(error):
        raise error
    if archive_dir.is_symlink() or directory.is_symlink() or specs_root.is_symlink():
        return ["规格根目录不能是软链"]
    if directory.exists():
        for parent, dirs, names in os.walk(directory, onerror=fail):
            for name in sorted(dirs + names):
                path = Path(parent) / name
                if path.is_symlink():
                    return [f"规格路径不能是软链：{path}"]
                if path.suffix == ".md" and name in names:
                    files.append(path)
    if not files:
        meta = archive_dir / ".openspec.yaml"
        if meta.is_file() and not meta.is_symlink():
            result = subprocess.run(["yq", "-o", "json", ".skip_specs", str(meta)],
                                    capture_output=True, timeout=10)
            if result.returncode == 0 and result.stdout.strip() == b"true":
                return []
        return ["没有发现 delta，只有显式 skip_specs: true 可跳过"]
    if not specs_root.is_dir():
        raise ValueError(f"主 spec 根目录不存在：{specs_root}（用 --specs-root 指定）")
    for delta_path in sorted(files):
        rel = delta_path.relative_to(directory)
        if len(rel.parts) < 2 or rel.name != "spec.md":
            problems.append(f"无法核验的 delta 路径：{rel}")
            continue
        cap = rel.parent.as_posix()
        text = delta_path.read_text(encoding="utf-8")
        delta = parse_delta(text)
        expected = requirement_bodies(text)
        if not any(delta.values()):
            problems.append(f"{cap}: 没有可核验的 delta 条目")
            continue
        main_path = specs_root / rel
        if any((specs_root / part).is_symlink() for part in [rel, *rel.parents]):
            problems.append(f"{cap}: 主规格路径不能是软链")
            continue
        actual = (requirement_bodies(main_path.read_text(encoding="utf-8"))
                  if main_path.is_file() else {})
        if not main_path.is_file() and (delta["ADDED"] or delta["MODIFIED"] or delta["RENAMED"]):
            problems.append(f"{cap}: 主 spec 不存在（{main_path}），delta 一条都没同步")
            continue
        for kind in ("ADDED", "MODIFIED"):
            for name in delta[kind]:
                n = len(actual.get(name, []))
                if n == 0:
                    problems.append(f"{cap}: {kind} 未同步：{name}")
                elif n > 1:
                    problems.append(f"{cap}: {kind} 在主 spec 出现 {n} 次（应替换而非追加）：{name}")
                elif differences is not None and expected[name] != actual[name]:
                    differences.extend(difflib.unified_diff(
                        expected[name][0].splitlines(), actual[name][0].splitlines(),
                        f"delta/{rel}: {name}", f"main/{rel}: {name}", lineterm="", n=1))
        for name in delta["REMOVED"]:
            if name in actual:
                problems.append(f"{cap}: REMOVED 仍在主 spec：{name}")
        for old, new in delta["RENAMED"]:
            if old in actual:
                problems.append(f"{cap}: RENAMED 旧名仍在主 spec：{old}")
            if len(actual.get(new, [])) != 1:
                problems.append(f"{cap}: RENAMED 新名在主 spec 出现 {len(actual.get(new, []))} 次：{new}")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="核对归档 change 的 delta 已同步进主 spec")
    ap.add_argument("--archive-dir", required=True,
                    help="归档目录，如 openspec/changes/archive/2026-10-21-foo")
    ap.add_argument("--specs-root", default=None,
                    help="主 spec 根目录，缺省为归档目录向上推出的 openspec/specs")
    args = ap.parse_args(argv)

    archive_dir = Path(args.archive_dir)
    if not archive_dir.is_dir():
        print(f"delta_sync_check: 归档目录不存在：{archive_dir}", file=sys.stderr)
        return 2
    specs_root = Path(args.specs_root) if args.specs_root else archive_dir.resolve().parents[2] / "specs"
    try:
        differences = []
        problems = check(archive_dir, specs_root, differences)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"delta_sync_check: 无法完成核验：{exc}", file=sys.stderr)
        return 2
    if differences:
        print("delta_sync_check: 正文差异，提交前须核对语义：")
        print("\n".join(differences))
    if problems:
        print(f"delta_sync_check: ✗ {len(problems)} 处 delta 未同步进主 spec（{archive_dir.name}）")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"delta_sync_check: ✓ delta 路径与需求名称核验通过（{archive_dir.name}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
