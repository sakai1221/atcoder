#!/usr/bin/env python3
"""AtCoder Problems の API から AC した問題を取得し、docs/roadmap.md の該当行に [x] を付ける。

Usage: road_sync.py <AtCoder ID> <roadmap.md>
AtCoder Problems の取り込みは数時間〜数日遅れることがある (最近の AC は road ok で付ける)。road a から呼ばれる。
"""
import json
import re
import sys
import time
import urllib.request

API = "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user={}&from_second={}"


def fetch_ac(user):
    ac = set()
    since = 0
    latest = 0
    while True:
        req = urllib.request.Request(API.format(user, since), headers={"User-Agent": "roadmap-sync"})
        with urllib.request.urlopen(req, timeout=30) as res:
            subs = json.load(res)
        for s in subs:
            if s["result"] == "AC":
                ac.add(s["problem_id"])
            latest = max(latest, s["epoch_second"])
        if len(subs) < 500:  # 1 回で最大 500 件返る
            return ac, latest
        since = latest + 1
        time.sleep(1)  # API への負荷を抑える


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    user, path = sys.argv[1], sys.argv[2]
    try:
        ac, latest = fetch_ac(user)
    except Exception as e:  # ネットワーク・ID 間違いなど
        print(f"AtCoder Problems から取得できない: {e}")
        return 1

    lines = open(path, encoding="utf-8").read().split("\n")
    marked = []
    for i, line in enumerate(lines):
        m = re.match(r"- \[ \] .*?`new (\S+) (\S+)`", line)
        if m and f"{m.group(1)}_{m.group(2)}" in ac:
            lines[i] = line.replace("- [ ]", "- [x]", 1)
            marked.append(f"{m.group(1)} {m.group(2)}")
    if marked:
        open(path, "w", encoding="utf-8").write("\n".join(lines))
        for p in marked:
            print(f"[x] {p}")
    else:
        print("新しく [x] を付ける問題はない")
    if latest:
        print(f"(AtCoder Problems にある最新の提出: {time.strftime('%Y-%m-%d %H:%M', time.localtime(latest))}。これより後の AC はまだ入っていない)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
