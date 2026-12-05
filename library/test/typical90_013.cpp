// verify: https://atcoder.jp/contests/typical90/tasks/typical90_m
// test: contest/typical90/m/test
#include <bits/stdc++.h>
using namespace std;
using ll = long long;
#include <atcoder/all>
using namespace atcoder;
#include "graph/dijkstra.hpp"

int main() {
  int n, m;
  cin >> n >> m;
  vector<vector<pair<int, ll>>> g(n);
  for (int i = 0; i < m; i++) {
    int a, b;
    ll c;
    cin >> a >> b >> c;
    a--, b--;
    g[a].push_back({b, c});
    g[b].push_back({a, c});
  }
  auto [d1, par1] = dijkstra(g, 0);
  auto [dn, parn] = dijkstra(g, n - 1);
  // 経路復元の確認: 0 → v の経路の重みの合計が d1[v] になる
  for (int v = 0; v < n; v++) {
    auto path = restore_path(par1, v);
    assert(path.front() == 0 && path.back() == v);
    ll sum = 0;
    for (int i = 0; i + 1 < (int)path.size(); i++) {
      ll best = LLONG_MAX;
      for (auto [to, w] : g[path[i]])
        if (to == path[i + 1]) best = min(best, w);
      sum += best;
    }
    assert(sum == d1[v]);
  }
  for (int k = 0; k < n; k++) cout << d1[k] + dn[k] << '\n';
}
