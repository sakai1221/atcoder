#pragma once
#include <bits/stdc++.h>

// グリッドの BFS (上下左右に 1 マスずつ動くときの最短手数)
//   auto dist = grid_bfs(s, si, sj);
//     dist[i][j]: (si, sj) から (i, j) への最短手数。行けないマスと壁は -1
//   grid_bfs(s, si, sj, wall): 壁の文字を指定する (省略すると '#')
//   grid_bfs(s, starts, wall): 始点が複数のとき (starts は {i, j} の vector)。各マスへの一番近い始点からの手数
// s は vector<string>。添字は 0 始まり (入力の座標が 1 始まりなら 1 引いて渡す)
// 斜め移動・ワープ・向きなどの状態があるときは使えない (スニペット bfs / bfs01 で書く)
// 計算量: O(HW)
// verify: abc007 C (atc002 A と同じ問題)

inline std::vector<std::vector<int>> grid_bfs(const std::vector<std::string> &s,
                                              const std::vector<std::pair<int, int>> &starts,
                                              char wall = '#') {
  int h = s.size(), w = h ? s[0].size() : 0;
  std::vector<std::vector<int>> dist(h, std::vector<int>(w, -1));
  std::queue<std::pair<int, int>> q;
  for (auto [i, j] : starts) {
    if (dist[i][j] != -1) continue;
    dist[i][j] = 0;
    q.push({i, j});
  }
  const int di[4] = {1, 0, -1, 0}, dj[4] = {0, 1, 0, -1};
  while (!q.empty()) {
    auto [i, j] = q.front();
    q.pop();
    for (int d = 0; d < 4; d++) {
      int ni = i + di[d], nj = j + dj[d];
      if (ni < 0 || ni >= h || nj < 0 || nj >= w) continue;
      if (s[ni][nj] == wall || dist[ni][nj] != -1) continue;
      dist[ni][nj] = dist[i][j] + 1;
      q.push({ni, nj});
    }
  }
  return dist;
}

inline std::vector<std::vector<int>> grid_bfs(const std::vector<std::string> &s, int si, int sj,
                                              char wall = '#') {
  return grid_bfs(s, std::vector<std::pair<int, int>>{{si, sj}}, wall);
}
