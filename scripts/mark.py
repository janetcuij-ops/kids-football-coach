"""Freeze a moment and draw who to look at and where the ball could go. Settings: references/mark-example.json"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
from common import font, info, need, secs
need('ffmpeg', 'ffprobe'); C = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]
if os.path.exists(OUT): sys.exit(f"文件已存在，请换个名字：{OUT}")
OW, OH = C.get('size', [1280, 720]); W, H, D = info(C['video']); t0, L, FPS = secs(C.get('start', 0)), float(C['seconds']), 30; text = C.get('text', True); good = C.get('good', True)
if t0+L > D+.2: sys.exit("开始时间加长度超过了视频")
YE, RD, BU, GN = (40,205,255), (70,70,255), (255,190,60), (90,235,90); K = OW/1280 if OW >= OH else OW/1080
def pill(t, s, bg, fg=(12,22,34), tail=False):
    f = font(int(s*K)); p = int(18*K); w, h = int(f.getlength(t))+2*p, int(s*K*1.7); q = int(12*K) if tail else 0
    i = Image.new('RGBA', (w, h+q), (0,0,0,0)); d = ImageDraw.Draw(i); d.rounded_rectangle((0,0,w-1,h-1), int(9*K), fill=(*bg,245))
    if tail: d.polygon([(w/2-q,h-2),(w/2+q,h-2),(w/2,h+q-1)], fill=(*bg,245))
    d.text((w/2, h/2), t, font=f, fill=fg, anchor='mm'); return cv2.cvtColor(np.array(i), cv2.COLOR_RGBA2BGRA)
def paste(im, o, x, y, a=1.):
    h, w = o.shape[:2]; x, y = int(x), int(y); x0, y0, x1, y1 = max(x,0), max(y,0), min(x+w,OW), min(y+h,OH)
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    c = o[y0-y:y1-y, x0-x:x1-x]; al = c[...,3:]/255.*a; im[y0:y1,x0:x1] = (im[y0:y1,x0:x1]*(1-al)+c[...,:3]*al).astype(np.uint8)
def title():
    f, g = font(int(34*K)), font(int(26*K)); w = int(f.getlength(C['title']))+int(120*K); h = int(70*K); i = Image.new('RGBA', (w,h), (0,0,0,0)); d = ImageDraw.Draw(i)
    d.rounded_rectangle((0,0,w-1,h-1), int(11*K), fill=(12,22,34,225)); b = int(84*K); d.rounded_rectangle((0,0,b,h-1), int(11*K), fill=(110,230,110,255) if good else (255,150,70,255))
    d.text((b/2,h/2), '好' if good else '要改', font=g, fill=(12,22,34), anchor='mm'); d.text((b+16*K,h/2), C['title'], font=f, fill='white', anchor='lm'); return cv2.cvtColor(np.array(i), cv2.COLOR_RGBA2BGRA)
cam = np.array(C.get('camera') or [[0, W/2, H/2, min(W, H*OW/OH)]], float)
def view(t):
    x, y, w = (np.interp(t, cam[:,0], cam[:,k]) for k in (1,2,3)); w = min(w, W, H*OW/OH); h = w*OH/OW; return np.clip(x-w/2, 0, W-w), np.clip(y-h/2, 0, H-h), w
V = np.array([view(i/FPS) for i in range(int(L*FPS)+1)]); k = np.hanning(19); k /= k.sum(); V = np.stack([np.convolve(np.pad(V[:,j], 9, 'edge'), k, 'valid') for j in range(3)], 1)
def draw(base, v, z, u):
    """u: 0..1 through the freeze. Order: look first, then the choice."""
    x0, y0, w = v; s = OW/w; P = lambda p: np.array([(p[0]-x0)*s, (p[1]-y0)*s]); on = lambda a, b=.12: float(np.clip((u-a)/b, 0, 1)); e = min(on(0,.05), float(np.clip((1-u)/.05, 0, 1)))
    im = (base*(1-.25*e)).astype(np.uint8); hs = cv2.cvtColor(base, cv2.COLOR_BGR2HSV); turf = cv2.GaussianBlur((((hs[...,0]>32)&(hs[...,0]<98)&(hs[...,1]>30))*255).astype(np.uint8), (5,5), 0)[...,None]/255.
    ms = [(z['me'], YE, 1.)] + [(m, RD if m['team']=='them' else BU, on(.08)) for m in z.get('marks', [])]
    for m, c, a in ms:
        o = im.copy(); hh = max(m['h']*s, 30); q = P(m['xy']); q = (int(q[0]), int(q[1])); ax = (int(hh*.42), int(hh*.16)); cv2.ellipse(o, q, ax, 0, 0, 360, c, -1, cv2.LINE_AA); o = cv2.addWeighted(o, .3, im, .7, 0); cv2.ellipse(o, q, ax, 0, 0, 360, c, max(3,int(4*K)), cv2.LINE_AA)
        al = turf*a*e; im = (im*(1-al)+o*al).astype(np.uint8)
    g = on(.4, .15)
    for r in z.get('arrows', []):
        if g <= 0: break
        p, q = P(r['from']), P(r['to']); d = q-p; n = np.hypot(*d); d /= n; n *= g; hd = 26*K; o = im.copy(); step = n if good else 22*K; gap = 0 if good else 12*K; t = 0
        while t < n-hd*.7: b = min(t+step, n-hd*.7); cv2.line(o, tuple((p+d*t).astype(int)), tuple((p+d*b).astype(int)), GN, max(5,int(10*K)), cv2.LINE_AA); t = b+gap if gap else n
        T = p+d*n; nr = np.array([-d[1], d[0]]); cv2.fillPoly(o, [np.array([T, T-d*hd+nr*hd*.62, T-d*hd-nr*hd*.62]).astype(np.int32)], GN, cv2.LINE_AA); im = cv2.addWeighted(o, e, im, 1-e, 0)
    for m, c, a in ms:
        l = pill(m['label'], 24, (255,205,40) if c == YE else (255,130,120) if c == RD else (90,200,255), tail=c == YE); q = P(m['xy']); paste(im, l, np.clip(q[0]-l.shape[1]/2+m.get('dx',0)*s, 4, OW-l.shape[1]-4), q[1]-m['h']*s-l.shape[0]-8*K, a*e)
    if text:
        for key, y, c, a in (('look',150,(90,200,255),on(.08)), ('do',84,(110,230,110),g)):
            if z.get(key): paste(im, pill(z[key], 30, c), 34*K, OH-y*K, a*e)
    return im
fz = {int(round(z['at']*FPS)): z for z in C.get('freeze', [])}; TT = title() if text and C.get('title') else None; EN = pill(C['end'], 30, (110,230,110) if good else (255,175,100)) if text and C.get('end') else None
rd = subprocess.Popen(['ffmpeg','-nostdin','-v','error','-ss',str(t0),'-t',str(L),'-i',C['video'],'-an','-vf',f'fps={FPS}','-f','rawvideo','-pix_fmt','bgr24','-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',OUT], stdin=subprocess.PIPE)
i = c = 0
while True:
    b = rd.stdout.read(W*H*3)
    if len(b) < W*H*3: break
    v = V[min(i, len(V)-1)]; s = OW/v[2]; f = cv2.warpAffine(np.frombuffer(b, np.uint8).reshape(H,W,3), np.float32([[s,0,-v[0]*s],[0,s,-v[1]*s]]), (OW,OH), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    if i in fz:
        n = int(fz[i].get('hold', 5)*FPS); S = [draw(f, v, fz[i], u/n) for u in range(n)]
    else: S = [f]*(2 if any(0 < i-q < 24 for q in fz) else 1)          # half speed just after the freeze
    for im in S:
        im = im.copy()
        if TT is not None: paste(im, TT, 34*K, 28*K)
        if EN is not None and i > L*FPS-45 and i not in fz: paste(im, EN, 34*K, OH-84*K)
        wr.stdin.write(im.tobytes()); c += 1
    i += 1
wr.stdin.close(); wr.wait(); print(f'{OUT}  {c/FPS:.1f} 秒')
