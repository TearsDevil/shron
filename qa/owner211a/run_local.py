"""Disposable PostgreSQL + built frontend + native mobile acceptance, local only."""
import argparse,os,secrets,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--pg-bin',required=True);p.add_argument('--pg-port',type=int,required=True);p.add_argument('--port',type=int,required=True);p.add_argument('--chrome',required=True);p.add_argument('--out',required=True);p.add_argument('--reset',action='store_true');p.add_argument('--width',type=int);p.add_argument('--appearance',action='store_true');p.add_argument('--repeat',action='store_true');a=p.parse_args();assert not a.repeat or a.reset
root=Path(__file__).resolve().parents[2];out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);pg=Path(a.pg_bin).resolve();db='shron_mire063_owner211a';owner=2111000001;d=tempfile.TemporaryDirectory(prefix='shron-owner211a-');path=Path(d.name);data=path/'pg';pw=secrets.token_urlsafe(24);(path/'pw').write_text(pw);os.chmod(path/'pw',0o600)
env={**os.environ,'APP_ENV':'development','BOT_TOKEN':'0000000000:'+secrets.token_urlsafe(30),'SECRET_KEY':secrets.token_urlsafe(40),'DATABASE_URL':f'postgresql+asyncpg://postgres:{pw}@127.0.0.1:{a.pg_port}/{db}','GAME_DATA_DIR':str(root/'game_data'),'PYTHONPATH':str(root/'backend'),'WEBAPP_URL':'','REDIS_URL':'unix://'+str(path/'none.sock'),'GAME_DATA_AUTO_WATCH':'false','ENABLE_ADVENTURE164':'true','ENABLE_DECISION_MEMORY196':'true','ENABLE_OWNER_RESET211A':'true' if a.reset else 'false','ENABLE_OWNER_RESET211B':'true' if a.repeat else 'false','OWNER_RESET211A_TELEGRAM_ID':str(owner) if a.reset else '0','PGPASSWORD':pw};env.pop('DATABASE_SESSION_POOLER_HOST',None)
run=lambda args,**kw:subprocess.run(args,env=env,check=True,**kw)
server=None
try:
 run([str(pg/'initdb'),'-D',str(data),'-U','postgres','--auth=scram-sha-256','--pwfile='+str(path/'pw'),'--encoding=UTF8','--locale=C'])
 run([str(pg/'pg_ctl'),'-D',str(data),'-l',str(path/'postgres.log'),'-o',f'-h 127.0.0.1 -p {a.pg_port} -c unix_socket_directories=""','-w','start'])
 run([str(pg/'createdb'),'-h','127.0.0.1','-p',str(a.pg_port),'-U','postgres',db]);run([sys.executable,'-m','alembic','upgrade','head'],cwd=root/'backend')
 for sql in ['shron156_coop.sql','shron157_battles.sql','shron196_decision_memory.sql']+(['shron211a_owner_reset.sql'] if a.reset else [])+(['shron211b_owner_reset_generations.sql'] if a.reset else []):run([str(pg/'psql'),'-h','127.0.0.1','-p',str(a.pg_port),'-U','postgres','-d',db,'-v','ON_ERROR_STOP=1','-f',str(root/'ops'/sql)])
 if a.repeat:
  # Readiness requires the configured synthetic owner row before enabling repeat.
  run([sys.executable,'-c',"import asyncio,os; from app.core.database import AsyncSessionLocal,engine; from app.core.game_data import game_data_manager; from app.domains.hut.service import HutService\nasync def seed():\n await game_data_manager.reload(trigger='synthetic-owner-test')\n async with AsyncSessionLocal() as db: await HutService.get_or_create_player_session(db,int(os.environ['OWNER_RESET211A_TELEGRAM_ID']),None,'Ива')\n await engine.dispose()\nasyncio.run(seed())"],cwd=root/'backend')
 with (out/'server.log').open('w') as log:
  server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(a.port)],cwd=root/'backend',env=env,stdout=log,stderr=log)
  for i in range(120):
   if server.poll() is not None:raise RuntimeError('Native server stopped')
   try:
    if urllib.request.urlopen(f'http://127.0.0.1:{a.port}/health',timeout=.5).status==200:break
   except OSError:time.sleep(.25)
  else:raise RuntimeError('Native server unavailable')
  if a.repeat:
   run([sys.executable,str(Path(__file__).with_name('repeat211b.py')),'--url',f'http://127.0.0.1:{a.port}','--out',str(out),'--chrome',a.chrome,'--owner',str(owner)])
  elif a.appearance:
   run([sys.executable,str(Path(__file__).with_name('appearance.py')),'--url',f'http://127.0.0.1:{a.port}','--out',str(out),'--chrome',a.chrome])
  else:run([sys.executable,str(Path(__file__).with_name('native.py')),'--url',f'http://127.0.0.1:{a.port}','--out',str(out),'--chrome',a.chrome,'--owner',str(owner)]+(['--reset'] if a.reset else [])+(['--width',str(a.width)] if a.width else []))
finally:
 if server is not None:server.terminate();server.wait(timeout=10)
 if data.exists():subprocess.run([str(pg/'pg_ctl'),'-D',str(data),'-m','immediate','-w','stop'],env=env,check=False)
 if (path/'postgres.log').exists():
  print((path/'postgres.log').read_text()[-4000:])
 d.cleanup()
