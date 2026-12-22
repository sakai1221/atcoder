// verify: https://atcoder.jp/contests/typical90/tasks/typical90_aw
// test: contest/typical90/aw/test
#include <bits/stdc++.h>
using namespace std;
using ll = long long;
#include <atcoder/all>
using namespace atcoder;
#include "graph/kruskal.hpp"

int main() {
  int n, m;
  cin >> n >> m;
  // 区間 [l, r] の反転 = 差分の位置 l-1 と r の反転 → 頂点 l-1 — r の辺 (頂点は 0..n の n+1 個)
  vector<tuple<int, int, ll>> edges;
  for (int i = 0; i < m; i++) {
    ll c;
    int l, r;
    cin >> c >> l >> r;
    edges.push_back({l - 1, r, c});
  }
  auto t = kruskal(n + 1, edges);
  // used の確認: 使った辺の重みの合計が cost、本数は連結なら n 本
  ll sum = 0;
  for (int i : t.used) sum += get<2>(edges[i]);
  assert(sum == t.cost);
  if (t.connected) assert((int)t.used.size() == n);
  cout << (t.connected ? t.cost : -1) << "\n";
}
