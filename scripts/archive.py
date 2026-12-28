"""成长档案：把多场比赛的记录变成一个本机网页，点一下就播那一段。
用法：python3 archive.py 档案.json 成长档案文件夹     格式见 references/archive-example.json
原视频只读。已经剪过的短片会跳过，想重剪就先删掉那一段。"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

TYPES = {"goal": "进球", "conceded": "失球", "defend": "防守", "ball": "拿球传球", "move": "跑位沟通"}

def sec(t):
    s = 0
    for p in str(t).split(":"): s = s * 60 + float(p)
    return s

def show(s): return f"{int(s)//60}:{int(s)%60:02d}"

def length(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True)
    if r.returncode: sys.exit(f"打不开视频，可能没有下载完整：{v}")
    return float(r.stdout)

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    src, out = sys.argv[1:]; D = json.load(open(src, encoding="utf-8")); here = os.path.dirname(os.path.abspath(src))
    for d in ("短片", "封面", "好镜头"): os.makedirs(os.path.join(out, d), exist_ok=True)
    acts = {a["id"]: dict(a, tries=[]) for a in D.get("actions", [])}; jobs = []; M = []
    for n, m in enumerate(sorted(D["matches"], key=lambda m: m["date"])):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", m["date"]): sys.exit(f"日期要写成 2026-01-31：{m['date']}")
        v = os.path.join(here, os.path.expanduser(m["video"])); L = length(v); E = []
        for e in sorted(m["events"], key=lambda e: sec(e["time"])):
            t = sec(e["time"]); where = f"{m['date']} 对 {m['opponent']} {e['time']}"
            if e["type"] not in TYPES: sys.exit(f"{where}：type 只能是 {'、'.join(TYPES)}")
            if t > L: sys.exit(f"{where}：超过了视频长度 {show(L)}，请检查时间")
            i = f"{m['date']}_{n}_{int(t):05d}_{e['type']}"
            if any(x["id"] == i for x in E): sys.exit(f"{where}：同一秒有两条一样类型的记录")
            best = bool(e.get("best") or e["type"] == "goal")
            E.append(dict(id=i, t=t, at=show(t), type=e["type"], text=e.get("text", ""), result=e.get("result", ""), best=best))
            if e.get("action"):
                if e["action"] not in acts: sys.exit(f"{where}：actions 里没有“{e['action']}”")
                acts[e["action"]]["tries"].append(dict(id=i, month=m["date"][:7], ok=e.get("ok")))
            jobs.append((v, t, i, e["type"], best))
        def near(k):
            q = m.get(k) or {}; r = dict(text=q.get("text", ""), id=None)
            if q.get("time") and E:
                x = min(E, key=lambda x: abs(x["t"] - sec(q["time"]))); r["id"] = x["id"] if abs(x["t"] - sec(q["time"])) <= 6 else None
                if not r["id"]: print(f"提醒：{m['date']} 的 {k} 在 events 里找不到对应时刻，网页上不能点")
            return r
        M.append(dict(date=m["date"], opponent=m["opponent"], score=m.get("score", ""), good=near("good"), train=near("train"), ask=m.get("ask", ""), note=m.get("note", ""), events=E))

    def cut(j):
        v, t, i, k, best = j; goal = k in ("goal", "conceded"); a = max(0, t - (16 if goal else 6)); n = 21 if goal else 13
        X = [(f"短片/{i}.mp4", ["-ss", str(a), "-t", str(n), "-i", v, "-vf", "scale=960:-2", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", "-f", "mp4"]),
             (f"封面/{i}.jpg", ["-ss", str(t), "-i", v, "-frames:v", "1", "-vf", "scale=800:-2", "-q:v", "4", "-update", "1", "-f", "image2"])]
        if best: X.append((f"好镜头/{i}.mp4", ["-ss", str(a), "-t", str(n), "-i", v, "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "-f", "mp4"]))
        for f, c in X:
            f = os.path.join(out, f)
            if os.path.exists(f): continue
            r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *c, f + ".part"], capture_output=True, text=True)
            if r.returncode or not os.path.exists(f + ".part"): return f"{i}：{r.stderr[-200:] or '没有剪出来'}"
            os.replace(f + ".part", f)
    with ThreadPoolExecutor(3) as p: bad = [x for x in p.map(cut, jobs) if x]
    data = json.dumps(dict(player=D["player"], team=D.get("team", "我们队"), types=TYPES, matches=M, actions=list(acts.values())), ensure_ascii=False).replace("</", "<\\/")
    page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive.html"), encoding="utf-8").read().replace("/*DATA*/null", data)
    open(os.path.join(out, "打开成长档案.html"), "w", encoding="utf-8").write(page)
    print(f"{len(M)} 场，{len(jobs)} 个时刻，出错 {len(bad)}"); print("\n".join(bad))
    print("短片没有打码。整个文件夹只留在自己电脑里，不要上传。")
    if bad: sys.exit(1)

if __name__ == "__main__": main()
