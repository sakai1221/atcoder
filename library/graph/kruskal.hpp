#pragma once
#include <bits/stdc++.h>
#include <atcoder/dsu>

// クラスカル法 (最小全域木。つながっていなければ最小全域森)
//   vector<tuple<int, int, ll>> edges;  edges.push_back({u, v, w});  (u — v、重み w。向きは関係ない)
//   auto t = kruskal(n, edges);
//     t.cost     : 使った辺の重みの合計 (long long)
//     t.connected: n 頂点が全部 1 つにつながったか (false なら t.cost は各連結成分の最小全域木の合計)
//     t.used     : 使った辺の番号 (edges の添字)。重みの小さい順
// 頂点は 0 始まり。重みが負でもよい。最大全域木なら重みを -w にして入れ、t.cost を -1 倍する
// 計算量: O(M log M)
// verify: typical90 049

struct KruskalResult {
  long long cost;
  bool connected;
  std::vector<int> used;
};

template <class W>
KruskalResult kruskal(int n, const std::vector<std::tuple<int, int, W>> &edges) {
  int m = edges.size();
  std::vector<int> idx(m);
  std::iota(idx.begin(), idx.end(), 0);
  std::sort(idx.begin(), idx.end(), [&](int a, int b) { return std::get<2>(edges[a]) < std::get<2>(edges[b]); });
  atcoder::dsu uf(n);
  KruskalResult res{0, false, {}};
  for (int i : idx) {
    auto [u, v, w] = edges[i];
    if (uf.same(u, v)) continue;  // もうつながっている → 閉路になるので使わない
    uf.merge(u, v);
    res.cost += w;
    res.used.push_back(i);
  }
  res.connected = (int)res.used.size() == n - 1;
  return res;
}
