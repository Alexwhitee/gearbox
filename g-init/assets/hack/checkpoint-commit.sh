#!/usr/bin/env bash
# 仓根相对的文件清单。-- 限报告，--files 用于实现，--archive 使用完整提交标题。
set -euo pipefail
unset GIT_GLOB_PATHSPECS GIT_NOGLOB_PATHSPECS GIT_ICASE_PATHSPECS GIT_LITERAL_PATHSPECS
usage() {
  echo "用法: checkpoint-commit.sh <step> <描述> --|--files|--archive 文件..." >&2
  exit 2
}
[ -n "${1:-}" ] || usage
step="$1"
desc="${2:-}"
mode="${3:-}"
root="$(git rev-parse --show-toplevel)" || exit 2
cd "$root"
status="$(git status --porcelain)"
if [ -z "$mode" ] && [ -z "$status" ]; then
  echo "checkpoint($step): 无变更，跳过"
  exit 0
fi
[ "$#" -ge 4 ] || usage
case "$mode" in --|--files|--archive) ;; *) usage ;; esac
shift 3
paths=()
for path in "$@"; do
  case "$path" in ""|/*|*\\*|*/|*//*|[a-zA-Z]:*) usage ;; esac
  case "/$path/" in */../*|*/./*|*/.git/*) usage ;; esac
  if [ "$mode" != --files ]; then
    case "$path" in openspec/*) ;; *) usage ;; esac
  fi
  # Git 的 literal 路径也会递归匹配目录，包括已删除的目录。
  if [ -d "$path" ] || [ "$(git cat-file -t "HEAD:$path" 2>/dev/null || true)" = tree ]; then
    echo "拒绝目录，须逐个指定文件：$path" >&2
    exit 2
  fi
  paths+=("$path")
done
if [ "$mode" != --files ]; then
  untracked="$(git ls-files --others --exclude-standard -- . ':(exclude)openspec')"
  if ! git diff --quiet -- . ':(exclude)openspec' ||
     ! git diff --cached --quiet -- . ':(exclude)openspec' || [ -n "$untracked" ]; then
    echo "拒绝提交：openspec/ 外存在未提交改动，先完成代码提交并重新检查" >&2
    exit 1
  fi
fi
if [ "$mode" = --archive ]; then
  [ -n "$desc" ] || usage
  subject="$desc"
else
  subject="checkpoint($step)${desc:+: $desc}"
fi

# 同文件已有部分暂存时不能用工作树覆盖它。已暂存的删除不用再次 add。
export GIT_LITERAL_PATHSPECS=1
add_paths=()
for path in "${paths[@]}"; do
  if git diff --cached --quiet -- "$path"; then
    add_paths+=("$path")
  elif ! git diff --quiet -- "$path" ||
       { ! git ls-files --error-unmatch -- "$path" >/dev/null 2>&1 && { [ -e "$path" ] || [ -L "$path" ]; }; }; then
    echo "同一路径存在不同的暂存和工作树内容，拒绝覆盖：$path" >&2
    exit 1
  fi
done
if [ "${#add_paths[@]}" -gt 0 ]; then
  git add -A -- "${add_paths[@]}"
fi
if git diff --cached --quiet -- "${paths[@]}"; then
  echo "checkpoint($step): 指定路径无变更，跳过"
  exit 0
fi
git commit --only -m "$subject" -- "${paths[@]}"
echo "✓ $subject"
