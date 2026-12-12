#pragma once
#include <bits/stdc++.h>

// 根付き木の DFS (親・深さ・部分木の大きさ・訪問順)。再帰しないので、一直線の深い木でも落ちない
//   auto t = tree_dfs(g, root);
//     t.par[v]  : v の親。根は -1
//     t.depth[v]: 根から v までの辺の本数
//     t.sz[v]   : v を根とする部分木の頂点数 (v 自身を含む)
//     t.order   : 行きがけ順 (親は必ず子より前)。逆順に回すと子が先 → 木 DP は for (v : order を逆順) で親に足し上げる
//     t.in[v]   : order の中の v の位置。v の部分木は order[in[v]] 〜 order[in[v] + sz[v] - 1] の連続した区間
//   tree_dfs(g): 根を頂点 0 にする
// g は無向の木 (隣接リスト、0 始まり)。根から行けない頂点は par = -1, depth = -1, sz = 0 のまま
// 計算量: O(N)
// verify: typical90 026

struct TreeDFS {
  std::vector<int> par, depth, sz, order, in;
};

inline TreeDFS tree_dfs(const std::vector<std::vector<int>> &g, int root = 0) {
  int n = g.size();
  TreeDFS t{std::vector<int>(n, -1), std::vector<int>(n, -1), std::vector<int>(n, 0), {}, std::vector<int>(n, -1)};
  t.order.reserve(n);
  std::vector<int> st = {root};
  t.depth[root] = 0;
  while (!st.empty()) {
    int v = st.back();
    st.pop_back();
    t.in[v] = t.order.size();
    t.order.push_back(v);
    // 逆順に積むと、隣接リストの順に訪れる (再帰 DFS と同じ順)
    for (int i = (int)g[v].size() - 1; i >= 0; i--) {
      int c = g[v][i];
      if (c == t.par[v]) continue;
      t.par[c] = v;
      t.depth[c] = t.depth[v] + 1;
      st.push_back(c);
    }
  }
  for (int i = (int)t.order.size() - 1; i >= 0; i--) {
    int v = t.order[i];
    t.sz[v] += 1;
    if (t.par[v] != -1) t.sz[t.par[v]] += t.sz[v];
  }
  return t;
}
