#pragma once
#include <bits/stdc++.h>
#include "graph/bfs.hpp"

// ダイクストラ法 (辺の重みが 0 以上のグラフの最短距離)
//   auto [dist, par] = dijkstra(g, s);
//     dist[v]: s から v への最短距離 (long long)。到達できなければ -1
//     par[v] : 最短経路で v の1つ前の頂点。s と到達できない頂点は -1
//   restore_path(par, t): s → t の頂点列 (graph/bfs.hpp のもの。この中で include 済み)
// g は vector<vector<pair<int, ll>>>。g[u] に {v, w} (u → v、重み w) を入れる。無向なら両向きに入れる
// 重みが負の辺があると使えない
// 計算量: O((N + M) log N)
// verify: typical90 013

struct DijkstraResult {
  std::vector<long long> dist;
  std::vector<int> par;
};

template <class W>
DijkstraResult dijkstra(const std::vector<std::vector<std::pair<int, W>>> &g, int s) {
  int n = g.size();
  std::vector<long long> dist(n, -1);
  std::vector<int> par(n, -1);
  using P = std::pair<long long, int>;  // (距離, 頂点)
  std::priority_queue<P, std::vector<P>, std::greater<P>> pq;
  dist[s] = 0;
  pq.push({0, s});
  while (!pq.empty()) {
    auto [d, v] = pq.top();
    pq.pop();
    if (d > dist[v]) continue;  // 後でもっと短い距離で入り直した古いもの
    for (auto [nv, w] : g[v]) {
      long long nd = d + w;
      if (dist[nv] != -1 && nd >= dist[nv]) continue;
      dist[nv] = nd;
      par[nv] = v;
      pq.push({nd, nv});
    }
  }
  return {dist, par};
}
