"""Hide every head and shirt name, blur everything beyond the pitch, drop the sound. macOS only, works offline.
Automatic masking can miss people: always look through the check picture before sharing."""
import argparse, collections, glob, os, platform, subprocess, sys, tempfile
import cv2, numpy as np
from common import clock, info, need, secs
a = argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('out'); a.add_argument('--start', default='0'); a.add_argument('--seconds', type=float)
a.add_argument('--keep-background', action='store_true'); a.add_argument('--extra', help='补漏：开始秒,结束秒,x,y,w,h，多个用分号隔开（按原画面像素）')
o = a.parse_args()
if platform.system() != 'Darwin': sys.exit("自动打码目前只支持 Mac。请用剪辑软件手动打码，不要直接发原片。")
need('ffmpeg', 'ffprobe', 'swiftc')
if os.path.exists(o.out): sys.exit(f"文件已存在，请换个名字：{o.out}")
W, H, D = info(o.video); FPS = 30; HERE = os.path.dirname(os.path.abspath(__file__))
EX = [[float(v) for v in s.split(',')] for s in o.extra.split(';')] if o.extra else []

def detect(exe, d, mode):
    ps = [subprocess.Popen([exe, d, '4', str(k), mode], stdout=subprocess.PIPE, text=True) for k in range(4)]; R = collections.defaultdict(list)
    out = [p.communicate()[0] for p in ps]
    if any(p.returncode for p in ps): sys.exit("人物识别没有跑完，不能用这次的结果")
    for l in ''.join(out).split():
        v = l.split(','); R[int(v[0])].append(tuple(map(float, v[1:7])))
    return R
def merge(L):
    """Head-and-name boxes for one frame. Whole people first; boxes sliced by a tile edge only count when nothing better covers them."""
    near = lambda x, y, w, h, Z: any(X-Q*.25 < x+w/2 < X+Q*1.25 and y+h*.5 > Y-T*.3 and y < Y+T*2.4 for X, Y, Q, T in Z)
    K = []
    for x, y, w, h, c, cut in sorted([b for b in L if b[4] > 0 and not b[5] and b[3] > H*.018], key=lambda b: -b[2]*b[3]):
        if any(X < x+w/2 < X+Q and y+h < Y+T*1.06 and y > Y+T*.12 for X, Y, Q, T in K): continue                       # only the legs of someone already found
        if any(abs(x+w/2-X-Q/2) < .3*Q and abs(y-Y) < .12*T and h < T*1.02 for X, Y, Q, T in K): continue
        K.append((x, y, w, h))
    Z = [(x-w*.06, y-h*.13, w*1.12, max(h*.46, w*(1.35 if y+h > H*.97 else .8))) for x, y, w, h in K]        # cut off by the bottom of the picture: the name sits lower in the box
    for x, y, w, h, c, cut in L:
        if c < 0 and not cut and h > H*.012 and not near(x, y, w, h, Z): Z.append((x-w*.08, y-h*.15, w*1.16, h*.85))
    spare = [(x-w*.1, y-h*(.45 if c > 0 else .6), w*1.2, h*(.9 if c > 0 else 1.4)) for x, y, w, h, c, cut in L if cut and h > H*.018]
    return Z, [q for q in spare if not near(q[0], q[1]+q[3]*.4, q[2], q[3]*.5, Z)]
def move(T, b):
    q = T@[b[0]+b[2]/2, b[1]+b[3]/2, 1]; k = np.sqrt(abs(np.linalg.det(T[:2,:2]))); return np.array([q[0], q[1], b[2]*k, b[3]*k])          # centre form
def follow(B, M):
    """Join boxes into tracks in camera-corrected space, then fill the frames where a child was missed."""
    n = len(B); inv = [np.linalg.inv(m) for m in M]; live, done = [], []
    for i in range(n):
        done += [t for t in live if i-t[-1][0] > 18]; live = [t for t in live if i-t[-1][0] <= 18]; C = [move(inv[i], b) for b in B[i]]; pairs = []
        for a, t in enumerate(live):
            j, p = t[-1]; q = t[max(0, len(t)-6)]; v = (p[:2]-q[1][:2])/(j-q[0]) if j > q[0] else np.zeros(2)
            for c, z in enumerate(C):
                d = np.hypot(*(p[:2]+v*(i-j)-z[:2])/(max(p[2], z[2]), max(p[3], z[3])))
                if d < .8+.04*(i-j) and .45 < z[3]/p[3] < 2.2: pairs.append((d, a, c))
        ua, uc = set(), set()
        for d, a, c in sorted(pairs):
            if a not in ua and c not in uc: ua.add(a); uc.add(c); live[a].append((i, C[c]))
        live += [[(i, z)] for c, z in enumerate(C) if c not in uc]
    out = [[] for _ in range(n)]
    def put(i, z, g=1.):
        q = move(M[i], (z[0]-z[2]/2, z[1]-z[3]/2, z[2], z[3])); w, h = q[2]*g, q[3]*g; out[i].append((q[0]-w/2, q[1]-h/2, w, h))
    for t in done+live:
        for (i, a), (j, b) in zip(t, t[1:]):
            for k in range(i+1, j): put(k, a+(b-a)*(k-i)/(j-i), 1.15)
        d = dict(t)
        for i, z in t:                                                        # one box sitting too low against its neighbours: cover both places
            near = [d[k] for k in range(i-6, i+7) if k in d and k != i]
            if len(near) > 3:
                m = np.median(near, 0)
                if (z[1]-z[3]/2)-(m[1]-m[3]/2) > .15*m[3] or z[3] < .7*m[3]: put(i, m, 1.1)
        for (i, z), s, far in ((t[0], -1, t[min(5, len(t)-1)]), (t[-1], 1, t[max(0, len(t)-6)])):
            v = (z-far[1])/(i-far[0]) if i != far[0] else z*0; v[2:] = 0
            for k in range(1, (14 if len(t) > 3 else 4)+1):
                if 0 <= i+s*k < n: put(i+s*k, z+v*s*k, 1.1+.02*k)
    for i in range(n):                                                        # one or two wrong frames must not show a face: also cover where heads were 0.1-0.2 s before and after
        for j in (i-4, i-2, i+2, i+4):
            if 0 <= j < n:
                for b in B[j]: q = move(M[i]@inv[j], b); out[i].append((q[0]-q[2]/2, q[1]-q[3]/2, q[2], q[3]))
    return out

with tempfile.TemporaryDirectory() as tmp:
    exe, src, dst = tmp+'/people', tmp+'/in', tmp+'/out'; os.mkdir(src); os.mkdir(dst)
    subprocess.run(['swiftc','-O',HERE+'/people.swift','-o',exe], check=True)
    cut = ['-ss', str(secs(o.start))] + (['-t', str(o.seconds)] if o.seconds else [])
    subprocess.run(['ffmpeg','-nostdin','-v','error',*cut,'-i',o.video,'-an','-vf',f'fps={FPS}','-q:v','2',src+'/%06d.jpg'], check=True)
    F = sorted(glob.glob(src+'/*.jpg')); n = len(F); det = detect(exe, src, 'body'); Q = [merge(det[i]) for i in range(n)]; B = [q[0] for q in Q]
    print(f"{n} 帧，平均每帧遮 {sum(map(len,B))/max(n,1):.1f} 人", flush=True)
    M = [np.eye(3)]; g0 = None                                   # camera motion, so a box can cover the frames where a child was missed
    for f in F:
        g = cv2.imread(f, 0); g = cv2.resize(g, (960, int(960*H/W)))
        if g0 is not None:
            m = None; p = cv2.goodFeaturesToTrack(g0, 400, .01, 8)
            if p is not None:
                q, s, _ = cv2.calcOpticalFlowPyrLK(g0, g, p, None); s = s.ravel() == 1
                if s.sum() > 12: m, _ = cv2.estimateAffinePartial2D(p[s], q[s])
            m = np.vstack([m, [0,0,1]]) if m is not None else np.eye(3); S = np.diag([W/960, W/960, 1]); M.append(S@m@np.linalg.inv(S)@M[-1])
        g0 = g
    def pix(im, raw, x, y, w, h):
        x0, y0, x1, y1 = [int(round(v)) for v in (max(x,0), max(y,0), min(x+w,W), min(y+h,H))]
        if x1-x0 < 2 or y1-y0 < 2: return
        c = raw[y0:y1, x0:x1]; k = (max(1, min(5, (x1-x0)//4)), max(1, min(5, (y1-y0)//4))); im[y0:y1, x0:x1] = cv2.resize(cv2.resize(c, k, interpolation=cv2.INTER_AREA), (x1-x0, y1-y0), interpolation=cv2.INTER_NEAREST)
    E = follow(B, M); edge = None
    for i, f in enumerate(F):
        im = cv2.imread(f); raw = im.copy(); J = B[i]+Q[i][1]+E[i]
        for x, y, w, h in J: pix(im, raw, x, y, w, h)
        for s, e, x, y, w, h in EX:
            if s <= i/FPS <= e: pix(im, raw, x, y, w, h)
        if not o.keep_background:
            sm = cv2.resize(raw, (480, int(480*H/W)), interpolation=cv2.INTER_AREA); hs = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
            t = ((hs[...,0] > 32) & (hs[...,0] < 95) & (hs[...,1] > 40) & (hs[...,2] > 40)); c = hs[int(sm.shape[0]*.6):int(sm.shape[0]*.9)][t[int(sm.shape[0]*.6):int(sm.shape[0]*.9)]]
            if len(c) > 500: t &= (hs[...,1] < np.percentile(c[:,1], 97)+18) & (hs[...,2] < np.percentile(c[:,2], 97)+45)   # advertising boards are a brighter, stronger green than grass
            t = t.astype(np.uint8); t = cv2.morphologyEx(cv2.morphologyEx(t, cv2.MORPH_OPEN, np.ones((3,3))), cv2.MORPH_CLOSE, np.ones((7,7)))
            q, lab, st, _ = cv2.connectedComponentsWithStats(t); hh = sm.shape[0]
            if q > 1 and st[1:,4].max() > .2*480*hh:
                l = 1+int(st[1:,4].argmax()); pit = lab == l
                run = np.stack([pit[k:hh-13+k] for k in range(14)]).mean(0) > .9; top = np.where(run.any(0), run.argmax(0), hh).astype(np.float32)   # first row with solid grass under it
                xs = np.arange(480); keep = top < hh*.75; fit = None
                if keep.sum() > 60:
                    v = top.copy(); 
                    for _ in range(4): fit = np.poly1d(np.polyfit(xs[keep], v[keep], 3)); keep &= np.abs(v-fit(xs)) < 7 if _ < 3 else keep   # noqa
                    e = np.interp(np.arange(W)/W*480, xs, fit(xs))*H/hh; edge = e if edge is None else .6*edge+.4*e
            if edge is not None:
                b = cv2.resize(cv2.GaussianBlur(cv2.resize(im, (W//24, H//24), interpolation=cv2.INTER_AREA), (0,0), 1.6), (W, H), interpolation=cv2.INTER_CUBIC)
                yy = np.arange(H)[:,None]; al = np.clip((edge[None]+H*.006-yy)/6+.5, 0, 1)[...,None].astype(np.float32); im = (im*(1-al)+b*al).astype(np.uint8)
        cv2.imwrite(f'{dst}/{i+1:06d}.jpg', im, [1, 95])
    left = detect(exe, dst, 'face'); bad = sorted({i for i, L in left.items() if any(b[4] > .5 for b in L)})
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-framerate',str(FPS),'-i',dst+'/%06d.jpg','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',o.out], check=True)
    T = []
    for i in range(0, n, 6):
        im = cv2.imread(f'{dst}/{i+1:06d}.jpg'); im = cv2.resize(im, (1200, int(1200*H/W)), interpolation=cv2.INTER_AREA); cv2.putText(im, f'{i/FPS:.1f}s', (8,34), 0, 1, (0,0,255), 3); T.append(im)
    chk = os.path.splitext(o.out)[0]+'_检查'
    for p in range(0, len(T), 6):
        t = T[p:p+6]; t += [np.zeros_like(T[0])]*(-len(t)%2); cv2.imwrite(f'{chk}{p//6+1}.jpg', np.vstack([np.hstack(t[k:k+2]) for k in range(0,len(t),2)]))
    print(f"打码后还认出疑似人脸的时间：{', '.join(f'{i/FPS:.1f}s' for i in bad[:20]) or '没有'}")
    print(f"请逐张放大看：{chk}*.jpg。漏掉的用 --extra 补，没看完不要发。")
