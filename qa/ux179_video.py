"""Encode actual captured Chromium screencast frames; idle gaps >1.2 s shortened.
Usage: python qa/ux179_video.py /tmp/proof/frames /tmp/proof/ux179.mp4
"""
import json, subprocess, sys
from pathlib import Path
frames=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
rows=json.loads((frames/'timestamps.json').read_text());assert len(rows)>20
concat=frames/'concat.txt';lines=[]
for i,r in enumerate(rows):
    p=frames/r['file'];assert p.is_file()
    dur=rows[i+1]['at']-r['at'] if i+1<len(rows) else 0.6
    lines.extend([f"file '{p}'", f'duration {min(1.2,max(0.04,dur)):.4f}'])
lines.append(f"file '{frames/rows[-1]['file']}'")
concat.write_text('\n'.join(lines)+'\n')
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),'-vf','fps=20,pad=ceil(iw/2)*2:ceil(ih/2)*2','-c:v','libx264','-preset','fast','-crf','25','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
