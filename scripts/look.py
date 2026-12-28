"""Contact sheets with time codes. The source video is never changed."""
import argparse, glob, math, os, subprocess, tempfile
import cv2, numpy as np
from common import clock, info, need, newdir, secs
a = argparse.ArgumentParser(); a.add_argument('video'); a.add_argument('--out', required=True)
a.add_argument('--every', type=float, default=20); a.add_argument('--at'); a.add_argument('--before', type=float, default=6); a.add_argument('--after', type=float, default=4)
a.add_argument('--fps', type=float, default=2); a.add_argument('--grid', action='store_true'); a.add_argument('--cols', type=int, default=4)
o = a.parse_args(); need('ffmpeg', 'ffprobe'); W, H, D = info(o.video)
if o.at:
    t = secs(o.at)
    if t >= D: raise SystemExit("这个时间超过了视频长度")
    t0, n, r = (t, 1, 1) if o.grid else (max(t-o.before, 0), 0, o.fps); L = 0 if o.grid else min(t+o.after, D)-t0
else: t0, r, L = 0, 1/o.every, D
newdir(o.out)
with tempfile.TemporaryDirectory() as tmp:
    if o.at:
        cmd = ['ffmpeg','-nostdin','-v','error','-ss',str(t0),'-i',o.video,'-an'] + (['-frames:v','1'] if o.grid else ['-t',str(L),'-vf',f'fps={r}']) + ['-q:v','2',f'{tmp}/%05d.jpg']
        subprocess.run(cmd, check=True); F = [(t0+i/r, f) for i, f in enumerate(sorted(glob.glob(tmp+'/*.jpg')))]
    else:
        F = []  # seek once per tile: quick even for a two-hour match
        for i in range(math.ceil(D/o.every)):
            f = f'{tmp}/{i:05d}.jpg'; subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',str(i*o.every),'-i',o.video,'-frames:v','1','-vf','scale=960:-2','-q:v','3',f])
            if os.path.exists(f): F.append((i*o.every, f))
    if o.grid:
        im = cv2.imread(F[0][1]); k = max(im.shape[1]/1920, 1)
        for x in range(0, im.shape[1], 100): cv2.line(im,(x,0),(x,im.shape[0]),(0,255,255),1); cv2.putText(im,str(x),(x+3,int(22*k)),0,.6*k,(0,0,255),2)
        for y in range(0, im.shape[0], 100): cv2.line(im,(0,y),(im.shape[1],y),(0,255,255),1); cv2.putText(im,str(y),(3,y-4),0,.6*k,(0,0,255),2)
        cv2.imwrite(f'{o.out}/grid.png', im); print(f'{o.out}/grid.png  {clock(t0)}  {W}x{H}')
    else:
        w = 640; h = int(w*H/W); per = o.cols*5
        for p in range(0, len(F), per):
            T = []
            for t, f in F[p:p+per]:
                im = cv2.resize(cv2.imread(f), (w, h), interpolation=cv2.INTER_AREA); cv2.putText(im, clock(t), (8,h-12), 0, .9, (0,0,0), 5); cv2.putText(im, clock(t), (8,h-12), 0, .9, (0,255,255), 2); T.append(im)
            T += [np.zeros((h,w,3),np.uint8)]*(-len(T)%o.cols)
            cv2.imwrite(f'{o.out}/sheet_{p//per+1:03d}.jpg', np.vstack([np.hstack(T[i:i+o.cols]) for i in range(0,len(T),o.cols)]))
        print(f'{len(F)} 格，{math.ceil(len(F)/per)} 张图，在 {o.out}')
