"""Clean 0961 only: no game data, art, migrations, runtime flags or DB logic."""
from pathlib import Path
import subprocess,json
base='165ae85a621fc61972c2e721855246779f095562'
allowed={
 'backend/app/main.py','backend/pyproject.toml','frontend/package.json','frontend/package-lock.json',
 'frontend/src/combat061/Battle098.tsx','frontend/src/combat061/battle098.css','frontend/src/combat061/FirstSkirmish143.tsx',
 'frontend/src/mire063/MireStory064.tsx','frontend/src/hunt087/Hunt.tsx','frontend/src/ridge067/RidgeEntry.tsx','frontend/src/grave173/GraveyardEntry173.tsx','frontend/src/ui/MobileShell030.tsx',
 'backend/tests/test_hotfix0961.py','qa/release096/container_smoke.py','qa/release096/http_assets.py','.github/workflows/shron0961-hotfix.yml','PROJECT_STATE.md','CHANGELOG.md',
}
paths=subprocess.check_output(['git','diff','--name-only',base,'HEAD'],text=True).splitlines()
assert all(p in allowed or p.startswith('qa/hotfix0961/') for p in paths),set(paths)-allowed
assert subprocess.check_output(['git','rev-parse','HEAD^'],text=True).strip()==base
assert not subprocess.check_output(['git','diff',base,'HEAD','--','game_data','frontend/public','backend/alembic','Dockerfile','Dockerfile.dockerignore','backend/app/domains'],text=True)
assert json.loads(Path('frontend/package.json').read_text())['version']=='0.9.6.1'
print('PASS: exact official parent; no game data, art, schema or combat mutation; paths',len(paths))
