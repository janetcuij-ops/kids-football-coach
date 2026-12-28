"""Shared helpers: time, fonts, ffmpeg."""
import json, os, shutil, subprocess, sys
from PIL import ImageFont

def need(*tools):
    for t in tools:
        if not shutil.which(t): sys.exit(f"缺少 {t}，请先安装")

def secs(t):
    if isinstance(t, (int, float)): return float(t)
    v = 0.0
    for p in str(t).split(':'): v = v*60 + float(p)
    return v

def clock(s):
    s = max(s, 0); return f"{int(s//3600):02d}:{int(s%3600//60):02d}:{s%60:04.1f}"

def info(path):
    if not os.path.isfile(path): sys.exit(f"找不到视频：{path}")
    j = json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation:format=duration','-of','json',path]))
    s = j['streams'][0]; w, h = s['width'], s['height']
    rot = next((abs(int(d['rotation'])) for d in s.get('side_data_list', []) if 'rotation' in d), 0)
    if rot in (90, 270): w, h = h, w
    return w, h, float(j['format']['duration'])

FONTS = ['/System/Library/Fonts/STHeiti Medium.ttc','/System/Library/Fonts/PingFang.ttc','C:/Windows/Fonts/msyhbd.ttc','C:/Windows/Fonts/msyh.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc']
def font(size):
    for f in FONTS:
        if os.path.exists(f): return ImageFont.truetype(f, size, index=1 if 'STHeiti' in f else 0)
    sys.exit("没有找到中文字体，请在 scripts/common.py 的 FONTS 里加一个")

def newdir(p):
    if os.path.exists(p) and os.listdir(p): sys.exit(f"文件夹已存在且不是空的，请换个名字：{p}")
    os.makedirs(p, exist_ok=True)
