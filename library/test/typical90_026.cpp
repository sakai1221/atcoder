// verify: https://atcoder.jp/contests/typical90/tasks/typical90_z
// test: contest/typical90/z/test
#include <bits/stdc++.h>
using namespace std;
using ll = long long;
#include <atcoder/all>
using namespace atcoder;
#include "graph/tree_dfs.hpp"
#include "graph/bfs.hpp"

int main() {
  int n;
  cin >> n;
  vector<vector<int>> g(n);
  for (int i = 0; i < n - 1; i++) {
    int u, v;
    cin >> u >> v;
    u--, v--;
    g[u].push_back(v);
    g[v].push_back(u);
  }
  auto t = tree_dfs(g);

  // 部分木の大きさ・行きがけ順の区間が正しいか (根を 0 にした素朴な数え方と比べる)
  assert(t.sz[0] == n && (int)t.order.size() == n && t.order[0] == 0);
  for (int v = 0; v < n; v++) {
    assert(t.order[t.in[v]] == v);
    int cnt = 0;  // v の子孫 (v を含む) を親をたどって数える
    for (int u = 0; u < n; u++) {
      for (int x = u; x != -1; x = t.par[x]) {
        if (x == v) { cnt++; break; }
      }
    }
    assert(cnt == t.sz[v]);
    for (int i = t.in[v]; i < t.in[v] + t.sz[v]; i++) {
      int x = t.order[i];
      while (x != -1 && x != v) x = t.par[x];
      assert(x == v);
    }
  }
  // 深さは BFS の距離と一致する。多始点 BFS は各始点からの距離の最小値と一致する
  auto d0 = bfs(g, 0).dist, d1 = bfs(g, n - 1).dist, dm = bfs(g, vector<int>{0, n - 1}).dist;
  for (int v = 0; v < n; v++) {
    assert(t.depth[v] == d0[v]);
    assert(dm[v] == min(d0[v], d1[v]));
  }

  // 本題: 深さの偶奇で 2 色に分け、多い方から N/2 個
  vector<int> even, odd;
  for (int v = 0; v < n; v++) (t.depth[v] % 2 == 0 ? even : odd).push_back(v + 1);
  auto &ans = even.size() >= odd.size() ? even : odd;
  for (int i = 0; i < n / 2; i++) cout << ans[i] << " \n"[i == n / 2 - 1];
}
