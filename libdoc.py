#!/usr/bin/env python3
"""自作ライブラリとスニペットの解説を作る。lib から呼ばれる。

  python3 libdoc.py              Markdown を標準出力に (lib が docs/lib.md に書く)
  python3 libdoc.py --term       ターミナル向けに整形して全体を出す
  python3 libdoc.py --term WORD  WORD を含む項目だけ出す (見出し → なければ本文の順に探す。見つからなければ終了コード 1)

中身は次のものから毎回作るので、解説を手で書き直す必要はない:
  - library/**/*.hpp の先頭のコメント
      1 行目           → 見出し (。で区切った残りは注意書き)
      "//   f(x): 説明" → 関数の表の 1 行 (さらに字下げした行は説明の続き)
      "//   auto [a, b] = f(x);" のように ; で終わる行 → 書き方として表に (下の字下げ行が説明)
      "計算量: ..." など字下げなしの行 → 箇条書き
  - library/test/*.cpp のうち、そのファイルを #include しているもの (関数を呼んでいる行を使用例に)
  - .vscode/cpp.code-snippets (展開結果)、template/template.cpp の [スニペット] 欄 (分類)
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIB = ROOT / "library"
SNIPPETS = ROOT / ".vscode" / "cpp.code-snippets"
TEMPLATE = ROOT / "template" / "template.cpp"


# ---------------------------------------------------------------- ライブラリ

def header_comment(path):
    """#pragma / #include / 空行を飛ばして、最初に続く // コメントの塊 (// を外したもの)。"""
    lines = []
    for line in path.read_text().splitlines():
        s = line.strip()
        if s.startswith("//"):
            lines.append(re.sub(r"^\s*// ?", "", line))
        elif lines:
            break
        elif s == "" or s.startswith("#"):
            continue
        else:
            break
    return lines


def split_title(text):
    """括弧の外の最初の「。」で見出しと残りに分ける。"""
    depth = 0
    for i, c in enumerate(text):
        if c in "(（":
            depth += 1
        elif c in ")）":
            depth -= 1
        elif c == "。" and depth == 0:
            return text[:i], text[i + 1:].strip()
    return text, ""


def code(s):
    s = s.strip().replace("|", "\\|")
    return f"`{s}`"


def sub_item(s):
    """'dist[v]: 説明' → '`dist[v]`: 説明'。"""
    m = re.match(r"^([\w\[\]., ]+?)\s*:\s+(.*)$", s)
    if m and len(m.group(1)) <= 12:
        return f"{code(m.group(1))}: {m.group(2)}"
    return s


def parse_library(lines):
    """コメントを見出し・関数の表・箇条書きに分ける。"""
    title, notes, rows = "", [], []
    if lines:
        title, rest = split_title(lines[0].strip())
        if rest:
            notes.append(rest)
    item_indent = None
    for line in lines[1:]:
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        s = line.strip()
        if indent == 0:
            notes.append(s)
            item_indent = None
            continue
        if item_indent is None or indent <= item_indent:
            m = re.match(r"^(\S.*?\))\s*:\s+(.*)$", s)
            if m:
                rows.append([m.group(1), [m.group(2)]])
                item_indent = indent
                continue
            if s.endswith(";"):
                rows.append([s, []])
                item_indent = indent
                continue
            if s.startswith("(") and s.endswith(")"):
                s = s[1:-1]
            notes.append(s)
            item_indent = None
            continue
        # 字下げが深い行は直前の項目の説明の続き。
        # 書き方の行 (; で終わる) の下は「dist[v]: 説明」のような返り値の説明、関数の行の下は説明の次の行
        call, desc = rows[-1]
        desc.append(sub_item(s) if call.endswith(";") else s)
    return title, notes, rows


def note_line(s):
    m = re.match(r"^(\S{1,8}?):\s*(.*)$", s)
    if m:
        return f"- **{m.group(1)}**: {m.group(2)}"
    return f"- {s}"


def test_body(path):
    """テストファイルの main 以降 (先頭の #include / using / コメントを除く)。"""
    lines = path.read_text().splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if s == "" or s.startswith(("#", "using ", "//")):
            i += 1
        else:
            break
    return lines[i:]


def examples(rel, names):
    """rel を #include しているテストから、names の関数を呼んでいる行を集める (assert は除く)。"""
    pat = re.compile(r'^\s*#include\s+"' + re.escape(rel) + r'"', re.M)
    call = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\s*\(") if names else None
    out = []
    for p in sorted((LIB / "test").glob("*.cpp")):
        if not pat.search(p.read_text()) or call is None:
            continue
        hits = [l.strip() for l in test_body(p)
                if call.search(l) and not l.strip().startswith(("assert", "//"))]
        if hits:
            out.append((p, hits))
    return out


LIB_GROUPS = [  # (ディレクトリ, 見出し)。library/ 直下のファイルは ""
    ("graph", "グラフ"),
    ("math", "数学"),
    ("string", "文字列"),
    ("", "デバッグ"),
]


def split_paren(text):
    """'見出し (補足)。続き' → ('見出し', '補足。続き')、'A (補足) B' → ('AB', '補足')。括弧がなければ (text, '')。"""
    depth, start = 0, None
    for i, c in enumerate(text):
        if c in "(（":
            if depth == 0 and start is None:
                start = i
            depth += 1
        elif c in ")）":
            depth -= 1
            if depth == 0 and start is not None:
                head, inside, after = text[:start].strip(), text[start + 1:i].strip(), text[i + 1:].strip()
                if not head:
                    return text, ""
                if after and not after.startswith("。"):  # 'A (補足) を入力' → 'A を入力'
                    return head + after, inside
                return head, (inside + after).strip()
    return text, ""


def library_items():
    """[(分野, rel, 短い見出し, md_lines)] を LIB_GROUPS の順に。"""
    items = []
    for path in sorted(LIB.rglob("*.hpp")):
        rel = path.relative_to(LIB).as_posix()
        if rel.startswith("test/"):
            continue
        title, notes, rows = parse_library(header_comment(path))
        head, detail = split_paren(title)
        md = []
        if detail:
            md.append(detail + "\n")
        if rel == "debug.hpp":
            md.append("テンプレートに最初から入っている (include 不要)。\n")
        else:
            md.append(f'```cpp\n#include "{rel}"\n```\n')
        if rows:
            md.append("| 書き方 | 意味 |\n|---|---|")
            for call, desc in rows:
                md.append(f"| {code(call)} | {'<br>'.join(d.replace('|', '\\|') for d in desc)} |")
            md.append("")
        if notes:
            md.append("\n".join(note_line(n) for n in notes) + "\n")
        names = sorted({n for call, _ in rows for n in re.findall(r"(\w+)\s*\(", call)
                        if n not in ("auto",)})
        for p, hits in examples(rel, names):
            md.append(f"**使用例** ([{p.name}](../library/test/{p.name}) から)\n")
            md.append("```cpp\n" + "\n".join(hits) + "\n```\n")
        d = rel.split("/")[0] if "/" in rel else ""
        items.append((d, rel, head, md))
    order = {d: i for i, (d, _) in enumerate(LIB_GROUPS)}
    items.sort(key=lambda it: (order.get(it[0], len(order)), it[1]))
    return items


# ---------------------------------------------------------------- スニペット

def load_snippets():
    # JSONC: 行頭が // の行だけ取り除く (本文の文字列中の // は残す)
    text = SNIPPETS.read_text()
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("//"))
    text = re.sub(r",(\s*[}\]])", r"\1", text)  # 末尾のカンマを許す
    res = []
    for name, sn in json.loads(text).items():
        prefix = sn["prefix"][0] if isinstance(sn["prefix"], list) else sn["prefix"]
        body = sn["body"] if isinstance(sn["body"], list) else [sn["body"]]
        res.append((prefix, sn.get("description", name), body))
    return res


def expand(body):
    """$1 / ${1:n} / ${1|a,b|} を既定値で埋め、$0 を消す。(展開結果, Tab で移る欄の既定値の列)"""
    lines = [l for l in body if l.strip() not in ("$0", "${0}")]  # $0 だけの行は消す
    text = "\n".join(lines)
    defaults = {}
    for m in re.finditer(r"\$\{(\d+):([^}]*)\}", text):
        defaults.setdefault(m.group(1), m.group(2))
    for m in re.finditer(r"\$\{(\d+)\|([^|]*)\|\}", text):
        defaults.setdefault(m.group(1), m.group(2).split(",")[0])
    text = re.sub(r"\$\{(\d+):([^}]*)\}", lambda m: m.group(2), text)
    text = re.sub(r"\$\{(\d+)\|([^|]*)\|\}", lambda m: defaults[m.group(1)], text)
    text = re.sub(r"\$\{(\d+)\}|\$(\d+)", lambda m: defaults.get(m.group(1) or m.group(2), ""), text)
    stops = [defaults[k] for k in sorted(defaults, key=int) if k != "0"]
    return text.rstrip(), stops


def categories():
    """template.cpp の '// [スニペット]' 欄から [(分類, [キーワード...])]。"""
    res, inside = [], False
    for line in TEMPLATE.read_text().splitlines():
        if line.startswith("// [スニペット]"):
            inside = True
        elif inside:
            m = re.match(r"^// (\S+): (.+)$", line)
            if not m:
                break
            res.append((m.group(1), m.group(2).split()))
    return res


def snippet_groups():
    """[(分類, [(prefix, 短い説明, md_lines)])]"""
    snips = {p: (p, d, b) for p, d, b in load_snippets()}
    groups, used = [], set()
    cats = categories() + [("その他", [p for p in snips])]
    for cat, keys in cats:
        items = []
        for k in keys:
            if k not in snips or k in used:
                continue
            used.add(k)
            prefix, desc, body = snips[k]
            head, detail = split_paren(desc)
            text, stops = expand(body)
            md = []
            if detail:
                md.append(detail + "\n")
            md.append(f"```cpp\n{text}\n```\n")
            if stops:
                md.append("Tab で順に書き換える所: " + " → ".join(code(s) for s in stops) + "\n")
            items.append((prefix, head, md))
        if items:
            groups.append((cat, items))
    return groups


# ---------------------------------------------------------------- Markdown

def build():
    """[(h2, h3, md_lines)] の項目 (lib <言葉> で引く) と、全体の Markdown。
    ライブラリは 1 ファイル = 1 つの ## 見出しにして --- で区切る。
    スニペットは最後に一覧表だけ置き、展開結果は lib <キーワード> のときだけ出す。"""
    libs = library_items()
    groups = snippet_groups()
    lib_groups = [(name, [it for it in libs if it[0] == d]) for d, name in LIB_GROUPS]
    lib_groups = [(name, its) for name, its in lib_groups if its]
    items = []
    out = [
        "# 自作ライブラリ・スニペット\n",
        "> library/ と .vscode/cpp.code-snippets から `libdoc.py` が自動で作る。このファイルは直接編集しない\n",
        "- **ライブラリ**: `main.cpp` に `#include \"…\"` を書く。提出時は `s` が中身を展開する",
        "- **スニペット**: `main.cpp` でキーワードを打って **Tab**。一覧は[一番下](#スニペット一覧)。展開結果は `lib <キーワード>` (例: `lib bfs`)",
        "- ACL (dsu・segtree・modint など) と std の使い方は `stl`\n",
        "| 分野 | ファイル | 中身 |\n|---|---|---|",
    ]
    for name, its in lib_groups:
        for i, (_, rel, head, _) in enumerate(its):
            out.append(f"| {('**' + name + '**') if i == 0 else ''} | [{rel}](#{anchor(rel + ' — ' + head)}) | {head} |")
    out.append("")
    for name, its in lib_groups:
        for _, rel, head, md in its:
            h = f"{rel} — {head}"
            out.append("---\n")
            out.append(f"## {h}\n")
            out.extend(md)
            out.append("[↑ 一覧へ](#自作ライブラリスニペット)\n")
            items.append((f"ライブラリ: {name}", h, md))
    out.append("---\n")
    out.append("## スニペット一覧\n")
    out.append("| 分類 | キーワード | 中身 |\n|---|---|---|")
    for cat, its in groups:
        for i, (prefix, head, md) in enumerate(its):
            out.append(f"| {('**' + cat + '**') if i == 0 else ''} | {code(prefix)} | {head} |")
            items.append((f"スニペット: {cat}", f"{prefix} — {head}", md))
    return items, "\n".join(out) + "\n"


def anchor(heading):
    """VSCode / GitHub の Markdown プレビューの見出しアンカー。"""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


# ---------------------------------------------------------------- ターミナル

def style(color):
    def f(code, s):
        return f"\033[{code}m{s}\033[0m" if color else s
    return f


def to_term(h2, h3, md, color):
    st = style(color)
    out = [st("1;36", f"■ {h3}") + st("2", f"   [{h2}]")]

    def inline(s):
        s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
        s = re.sub(r"\*\*([^*]+)\*\*", lambda m: st("1", m.group(1)), s)
        s = re.sub(r"`([^`]+)`", lambda m: st("33", m.group(1)), s)
        return s.replace("\\|", "|")

    in_code = False
    for block in md:
        for line in block.split("\n"):
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                out.append("    " + st("32", line))
            elif line.startswith("|"):
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
                if cells and (set("".join(cells)) <= set("-") or cells[0] == "書き方"):
                    continue
                out.append("  " + inline(cells[0]))
                for d in cells[-1].split("<br>"):
                    if d:
                        out.append("        " + inline(d))
            elif line.strip():
                out.append("  " + inline(line))
    return "\n".join(out) + "\n"


def search(items, word):
    w = word.lower()
    hit = [it for it in items if w in (it[0] + " " + it[1]).lower()]
    if not hit:
        hit = [it for it in items if w in "\n".join(it[2]).lower()]
    return hit


def main():
    items, md = build()
    args = sys.argv[1:]
    if not args or args[0] != "--term":
        sys.stdout.write(md)
        return 0
    color = (sys.stdout.isatty() or "--color" in args) and "NO_COLOR" not in os.environ
    words = [a for a in args[1:] if a != "--color"]
    targets = search(items, words[0]) if words else items
    if not targets:
        print(f'"{words[0]}" を含む項目がない (lib で全体を見る)')
        return 1
    print("\n".join(to_term(*it, color) for it in targets), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
