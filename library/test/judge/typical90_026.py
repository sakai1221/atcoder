#!/usr/bin/env python3
"""typical90 026 の判定 (答えが複数ある)。oj test --judge-command から呼ばれる: <入力> <出力> <サンプルの答え>
N/2 個の相異なる頂点で、どの 2 つも隣接していなければ AC (終了コード 0)。"""
import sys

inp = open(sys.argv[1]).read().split()
n = int(inp[0])
edges = {(min(a, b), max(a, b)) for a, b in zip(map(int, inp[1::2]), map(int, inp[2::2]))}
out = list(map(int, open(sys.argv[2]).read().split()))
ok = len(out) == n // 2 and len(set(out)) == len(out) and all(1 <= v <= n for v in out)
ok = ok and all((min(a, b), max(a, b)) not in edges for i, a in enumerate(out) for b in out[i + 1:])
sys.exit(0 if ok else 1)
