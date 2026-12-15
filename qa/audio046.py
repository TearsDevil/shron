"""Check deployed MP3 bytes and decode every frame using the isolated CI runner."""
from array import array
from pathlib import Path
import hashlib, json, math, subprocess
from imageio_ffmpeg import get_ffmpeg_exe

base=Path("frontend/public/assets/046")
expected=json.loads(Path("docs/046/manifest.json").read_text())
assert len(expected)==len(set(expected.values()))==len(list(base.glob("*.mp3")))==81
for key,sha in expected.items():
    path=base/(key+".mp3")
    data=path.read_bytes()
    assert hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==sha,key
    samples=array("h",subprocess.check_output([get_ffmpeg_exe(),"-v","error","-xerror","-i",str(path),
                  "-ac","1","-ar","12000","-f","s16le","-"]))
    assert len(samples)>480 and max(map(abs,samples))>10,key
    rms=math.sqrt(sum(v*v for v in samples)/len(samples))
    level=20*math.log10(rms/32768)
    print("PCM",key,round(len(samples)/12000,2),round(level,1),round(abs(samples[0]-samples[-1])/32768,4))
