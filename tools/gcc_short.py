#!/usr/bin/env python3
"""g++ のエラー出力を短くまとめる (t から呼ばれる)。

  python3 gcc_short.py <g++ の stderr を保存したファイル>

テンプレートのエラーは標準ライブラリの中の行が延々と出るが、知りたいのは
「自分のコードのどの行か」と「エラーの内容」「どの型で起きたか」だけなので、それを抜き出す。
- 場所: エラーが標準ライブラリの中なら、直前の「main.cpp:N: required from here」の行
- 型: 直前の「In instantiation of ... [with ...]」から、短い型引数だけ
- 型名は std:: や allocator を省いて短くする
全文はファイルに残っているので、足りなければそちらを見る。
"""
import re
import sys

LOC = re.compile(r"^(?P<file>[^:\s][^:]*):(?P<line>\d+):(?:(?P<col>\d+):)?\s*(?P<rest>.*)$")
SYS_PREFIXES = ("/usr/", "/opt/")
MAX_ERRORS = 3

RED = "\033[1;31m"
YELLOW = "\033[1;33m"
CYAN = "\033[36m"
DIM = "\033[2m"
RESET = "\033[0m"
if not sys.stdout.isatty():
    RED = YELLOW = CYAN = DIM = RESET = ""


def is_user(path):
    return not path.startswith(SYS_PREFIXES) and "ac-library" not in path


def strip_template_arg(s, name):
    """s から ', name<...>' (入れ子の <> を含む) を取り除く。"""
    out = []
    i = 0
    key = name + "<"
    while True:
        j = s.find(key, i)
        if j < 0:
            out.append(s[i:])
            break
        # 直前の ", " ごと消す
        k = j
        if s[max(0, k - 2):k] == ", ":
            k -= 2
        out.append(s[i:k])
        depth = 0
        p = j + len(name)
        while p < len(s):
            if s[p] == "<":
                depth += 1
            elif s[p] == ">":
                depth -= 1
                if depth == 0:
                    p += 1
                    break
            p += 1
        i = p
    return "".join(out)


def shorten(s):
    for name in ("std::allocator", "std::less", "std::hash", "std::equal_to", "std::char_traits"):
        s = strip_template_arg(s, name)
    s = re.sub(r"\b(?:std|__gnu_debug|__gnu_cxx|__cxx1998|__debug|__cxx11)::", "", s)
    s = s.replace("long long int", "ll").replace("long long unsigned int", "ull")
    s = s.replace("basic_string<char>", "string")
    s = re.sub(r"\s+>", ">", s)
    s = re.sub(r";\s*\w+ = (?=[;\]])", "", s)  # 省いた結果、空になった型引数 (_Hash = ; など)
    return s


# よくある原因の一言ヒント (メッセージに含まれる文字列 → ヒント)
HINTS = [
    ("hash function", "unordered_map / unordered_set のキーに pair などは使えない → map / set を使う"),
    ("comparison object must be invocable", "set / map の 2 番目の型引数は比較関数。set<T, bool> などと書いていないか"),
    ("no match for ‘operator+’ (operand types are ‘pair", "pair に + はない → 成分ごとに足す"),
    ("no match for ‘operator<<’", "その型は cout できない (vector など) → vout スニペットか debug()"),
    ("no match for ‘operator>>’", "その型は cin できない (vector など) → vin スニペット"),
    ("was not declared in this scope", "変数名・関数名の打ち間違いか、宣言より前で使っている"),
    ("expected ‘;’", "その行か 1 つ前の行で ; が抜けている"),
    ("expected ‘,’ or ‘;’", "1 つ前の行で ; が抜けている"),
    ("no matching function for call to", "引数の型か数が合っていない (int と ll の混在に注意)"),
    ("discards qualifiers", "const の付いたものを書き換えようとしている"),
]


def split_top(s):
    """'A = x; B = y<z; w>' を ; で区切る (<> の中の ; では区切らない)。"""
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "<([":
            depth += 1
        elif ch in ">)]":
            depth -= 1
        if ch == ";" and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())
    return parts


def with_clause(line):
    """'[with _Key = X; _Compare = bool; ...]' から短い型引数だけ返す。"""
    m = re.search(r"\[with (.*)\]", line)
    if not m:
        return ""
    keep = []
    for part in split_top(m.group(1)):
        if "=" not in part:
            continue
        lhs, rhs = part.split("=", 1)
        lhs, rhs = lhs.strip(), shorten(rhs.strip())
        if " " in lhs or lhs in ("_Alloc", "_Allocator", "_KeyOfValue", "_NodeGen", "_Arg", "_Args"):
            continue
        if len(rhs) > 60:
            continue
        keep.append(f"{lhs} = {rhs}")
    return "; ".join(keep[:5])


def source_line(path, n):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for i, text in enumerate(f, 1):
                if i == n:
                    return text.rstrip("\n").strip()
    except OSError:
        pass
    return ""


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    log_path = sys.argv[1]
    with open(log_path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    last_user = None      # 直前に見た自分のコードの場所 (file, line)
    last_with = ""        # 直前の In instantiation の型引数
    seen = set()
    items = []            # (kind, file, line, msg, types)
    for raw in lines:
        m = LOC.match(raw)
        if not m:
            continue
        path, ln, rest = m.group("file"), int(m.group("line")), m.group("rest")
        if "In instantiation of" in raw or "required from" in raw and "[with" in raw:
            w = with_clause(raw)
            if w:
                last_with = w
        if is_user(path) and ("required from" in rest or "required by" in rest):
            last_user = (path, ln)
            continue
        kind = None
        for k in ("error", "warning"):
            if rest.startswith(k + ":") or (" " + k + ":") in rest[:20]:
                kind = k
                break
        if kind is None:
            continue
        msg = shorten(rest.split(kind + ":", 1)[1].strip())
        if is_user(path):
            loc = (path, ln)
            types = ""
        else:
            if kind == "warning":
                continue  # 標準ライブラリの中の警告は無視
            loc = last_user or (path, ln)
            types = last_with
        key = (kind, loc, msg)
        if key in seen:
            continue
        seen.add(key)
        items.append((kind, loc[0], loc[1], msg, types))

    errors = [x for x in items if x[0] == "error"]
    warnings = [x for x in items if x[0] == "warning"]
    shown = errors[:MAX_ERRORS] if errors else warnings
    if not shown and errors == []:
        # 解析できなかった: そのまま頭だけ出す
        print("\n".join(lines[:30]))
        return 0

    for kind, path, ln, msg, types in shown:
        color = RED if kind == "error" else YELLOW
        label = "エラー" if kind == "error" else "警告"
        print(f"{color}{label}{RESET} {CYAN}{path}:{ln}{RESET}  {msg}")
        src = source_line(path, ln)
        if src:
            print(f"    {ln} | {src}")
        if types:
            print(f"    {DIM}型: {types}{RESET}")
        for needle, hint in HINTS:
            if needle in msg:
                print(f"    → {hint}")
                break
    rest_err = len(errors) - len(shown) if errors else 0
    if rest_err > 0:
        print(f"{DIM}(ほか {rest_err} 件。最初のエラーを直すと消えることが多い){RESET}")
    if errors:
        print(f"{DIM}全文: {log_path}{RESET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
