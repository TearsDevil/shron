"""Package an owner-only offline fallback; embeds only optimized output, not original PNGs."""
from pathlib import Path
import base64, json, re, sys
d=Path(sys.argv[1]); target=Path(sys.argv[2])
def data(path):
 return 'data:image/webp;base64,'+base64.b64encode((d/path).read_bytes()).decode()
manifest=json.loads((d/'actors.json').read_text())
images={f:data(f) for f in ['marsh.webp',*(s['src'] for s in manifest['pages'])]}
css=re.sub(r'url\("(ui/[^"]+)"\)',lambda m:'url("'+data(m[1])+'")',(d/'screen.css').read_text())
pixi=(d/'pixi.js').read_text().replace('</script','<\\/script')
lic=(d/'LICENSE-pixi.txt').read_text()
html=(d/'index.html').read_text().replace('<link rel="stylesheet" href="screen.css">','<style>'+css+'</style>')
html=html.replace('<script src="pixi.js"></script>','<!--\n'+lic+'\n-->\n<script>'+pixi+'</script>')
html=html.replace('<script src="game.js"></script>','<script>globalThis.SH116_IMAGES='+json.dumps(images)+';globalThis.SH116_ATLAS='+json.dumps(manifest)+';</script>\n<script>'+(d/'game.js').read_text()+'</script>')
target.write_text(html)
