"""Unit checks, no real approval mutation."""
import hashlib,json,pytest
from pathlib import PurePosixPath
from approved_docker_context import approved_paths,dockerignore_suffix
def fixture():
    r={'file':'shron227-private/atmosphere/ash.webp','bytes':3,'sha256':'a'*64}
    fp=hashlib.sha256(json.dumps([[r['file'],r['bytes'],r['sha256']]],separators=(',',':')).encode()).hexdigest()
    return {'approvedForPublic':True,'privateOnly':False,'ownerApprovalReference':'SYNTHETIC ONLY','filesFingerprint':fp,'approvedFingerprint':fp,'count':1,'files':[r]}
def test_declines_real_unapproved_and_malformed_fingerprint():
    for change in ({'approvedForPublic':False},{'privateOnly':True},{'ownerApprovalReference':None},{'approvedFingerprint':'wrong'},{'count':2}):
        with pytest.raises(AssertionError):approved_paths({**fixture(),**change})
def test_allowlist_never_allows_wildcard_or_sources():
    paths=approved_paths(fixture());assert paths==[PurePosixPath('shron227-private/atmosphere/ash.webp')]
    suffix=dockerignore_suffix(paths)
    assert '!frontend/public/assets/shron227-private/atmosphere/ash.webp' in suffix
    assert 'frontend/public/assets/shron227-private/*' in suffix
    assert not any('*' in l for l in suffix.splitlines() if l.startswith('!'))

def test_tracked_only_synthetic_context(tmp_path):
    import subprocess
    from pathlib import Path
    from approved_docker_context import prepare
    root=tmp_path/'source';root.mkdir()
    def git(*args):return subprocess.check_output(['git','-C',str(root),*args],text=True)
    git('init');git('config','user.name','SYNTHETIC TEST');git('config','user.email','synthetic@example.invalid')
    here=Path(__file__).resolve().parents[2]
    target=root/'frontend/build/release228Guard.mjs';target.parent.mkdir(parents=True)
    target.write_bytes((here/'frontend/build/release228Guard.mjs').read_bytes())
    m=fixture();r=m['files'][0];body=b'art';r['sha256']=hashlib.sha256(body).hexdigest()
    fp=hashlib.sha256(json.dumps([[r['file'],r['bytes'],r['sha256']]],separators=(',',':')).encode()).hexdigest()
    m.update(version=228,bytes=3,fileTypes={'WebP':1,'manifest':0,'originalFoley':0},filesFingerprint=fp,approvedFingerprint=fp)
    (root/'.dockerignore').write_text('frontend/public/assets/shron227-private/\n')
    (root/'.gitignore').write_text('local_secret.env\n')
    (root/'local_secret.env').write_text('SYNTHETIC NEVER COPY')
    manifest=root/'qa/release228/publication228.json';manifest.parent.mkdir(parents=True);manifest.write_text(json.dumps({'approvedForPublic':False}))
    git('add','.');git('commit','-m','synthetic source-only')
    m['approvedSourceSha']=git('rev-parse','HEAD').strip()
    manifest.write_text(json.dumps(m))
    art=root/'frontend/public/assets'/r['file'];art.parent.mkdir(parents=True);art.write_bytes(body)
    git('add','.');git('commit','-m','synthetic exact approval')
    dest=tmp_path/'context';prepare(root,dest)
    assert not (dest/'local_secret.env').exists()
    assert not (dest/'.git').exists()
    assert (dest/'frontend/public/assets'/r['file']).read_bytes()==body
    assert '!frontend/public/assets/'+r['file'] in (dest/'.dockerignore').read_text()

    # A future commit that adds anything outside the approved art/manifest
    # requires a new approved source SHA, even if the art bytes are identical.
    (root/'unrelated.txt').write_text('SYNTHETIC')
    git('add','unrelated.txt');git('commit','-m','unapproved extra')
    with pytest.raises(AssertionError,match='unapproved source'):
        prepare(root,tmp_path/'must-not-exist')
    assert not (tmp_path/'must-not-exist').exists()
