"""Count events.csv. Unclear ones are listed but never enter a success rate."""
import csv, sys
OK = {'pass':{'ok','lost','unclear'},'carry':{'ok','lost','unclear'},'duel':{'won','safe','lost','unclear'},'shot':{'goal','saved','off','unclear'}}
rows = []
for i, r in enumerate(csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')), 2):
    r = {k:(v or '').strip() for k, v in r.items() if k}
    if r.get('type') not in OK or r.get('result') not in OK[r['type']]: sys.exit(f"第 {i} 行填错了：{r}")
    if r['type'] in ('pass','carry') and r.get('pressed') not in ('yes','no'): sys.exit(f"第 {i} 行的 pressed 要填 yes 或 no")
    rows.append(r)
def n(**k): return sum(all(r.get(a) in (b if isinstance(b, tuple) else (b,)) for a, b in k.items()) for r in rows)
def rate(name, **k):
    g, b, u = n(result='ok', **k), n(result='lost', **k), n(result='unclear', **k)
    print(f"{name}：看得清 {g+b} 次，成功 {g} 次" + (f"（{100*g/(g+b):.0f}%）" if g+b >= 10 else "") + (f"；看不清 {u} 次，没算" if u else ""))
rate('传球', type='pass'); b = ('pass','carry')
rate('没人贴近时处理球', type=b, pressed='no'); rate('对手贴近时处理球', type=b, pressed='yes')
print(f"争抢和防守 {n(type='duel')} 次：抢到 {n(type='duel',result='won')}，没抢到但没出危险 {n(type='duel',result='safe')}，吃亏 {n(type='duel',result='lost')}，看不清 {n(type='duel',result='unclear')}")
print(f"射门 {n(type='shot')} 次，进 {n(type='shot',result='goal')} 个")
print("少于 10 次的不写百分比。这是镜头里看得见的次数，不保证是全部。")
