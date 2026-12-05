// verify: https://atcoder.jp/contests/abc007/tasks/abc007_3
// test: contest/abc007/3/test
#include <bits/stdc++.h>
using namespace std;
using ll = long long;
#include <atcoder/all>
using namespace atcoder;
#include "graph/grid_bfs.hpp"

int main() {
  int h, w, si, sj, gi, gj;
  cin >> h >> w >> si >> sj >> gi >> gj;
  si--, sj--, gi--, gj--;
  vector<string> s(h);
  for (int i = 0; i < h; i++) cin >> s[i];
  auto dist = grid_bfs(s, si, sj);
  // 始点を複数にした版の確認: 始点 1 つなら同じ結果、ゴールも始点に足すと各マスは近い方からの手数
  assert(grid_bfs(s, vector<pair<int, int>>{{si, sj}}) == dist);
  auto dist2 = grid_bfs(s, {{si, sj}, {gi, gj}}, '#');
  assert(dist2[gi][gj] == 0 && dist2[si][sj] == 0);
  cout << dist[gi][gj] << '\n';
}
