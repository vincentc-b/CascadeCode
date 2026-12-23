from pathlib import Path
import hashlib, json, os, subprocess, tarfile, sys
from cascade.workspace import ProjectContext
from cascade.workspace.visual_context import resolve_visual_context, stage_visual_context
root = Path.cwd()
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
pins = Path('/home/ubuntu/dev/CascadeCode/.cascade/worktrees/epic_epic_067/.cascade/dependencies/epic_067')
archive, engine = pins/'impeccable-source.tar.gz', pins/'impeccable'
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(archive) == '58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73'
assert digest(engine) == '0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8'
prefix = 'impeccable-cd6468b3fa292d0c1625ebf275e0221d14858b77/'
references = ['SKILL.md','reference/operate.md','reference/critique.md','reference/critique-rubric.md','reference/audit.md','reference/layout.md','reference/harden.md','reference/adapt.md','reference/polish.md','reference/craft-floor.md']
record = {'revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'archive':str(archive),'archive_sha256':digest(archive),'engine_sha256':digest(engine),'reference_sha256':{},'source_sha256':{},'commands':[]}
with tarfile.open(archive) as tar:
    version = tar.extractfile(prefix+'ENGINE_VERSION').read().decode().strip()
    assert version == '0.1.51'
    record['ENGINE_VERSION']=version
    for name in references:
        data=tar.extractfile(prefix+'.agents/skills/impeccable/'+name).read()
        record['reference_sha256'][name]=hashlib.sha256(data).hexdigest()
        (out/Path(name).name).write_bytes(data)
        if name=='SKILL.md':
            assert '4.13.16' in data.decode()
surface='cascade/war_room/templates/war_room.html'
visual='cascade/war_room/UI-DESIGN.md'
tokens=['cascade/war_room/static/'+name for name in ('war_room.css','plan_viewer.css','dependency_review.css')]
inputs=['PRODUCT.md', visual,surface,*tokens,*[str(p) for p in Path('skills/roles').glob('*/SKILL.md') if p.parent.name in ('frugal_engineering','software_developer','code_reviewer')],'skills/design/SKILL.md','skills/ui-design/SKILL.md',*['cascade/war_room/static/'+n for n in ('war_room.js','branch_sync_ui.js','open_reviews_pane.js','epic_close_review_ui.js')]]
for path in inputs:
    record['source_sha256'][path]=digest(root/path)
ctx=resolve_visual_context(ProjectContext.colocated(root),surface,visual)
with stage_visual_context(ctx,token_paths=tokens) as staged:
    assert staged.product_path.read_bytes()==ctx.product_path.read_bytes()
    assert staged.design_path.read_bytes()==ctx.visual_path.read_bytes()
    assert (staged.cwd/staged.target).read_bytes()==ctx.surface.read_bytes()
    env={'PATH':os.environ['PATH'],'IMPECCABLE_OFFLINE':'1','IMPECCABLE_NO_TELEMETRY':'1','IMPECCABLE_NO_UPDATE_CHECK':'1'}
    for key in ('HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME'):
        folder=staged.cwd/key
        folder.mkdir()
        env[key]=str(folder)
    for args in (['--version'],['context','--target',str(staged.target),'--command','critique'],['design-lookup','--target',str(staged.target),'overview','--panel']):
        argv=[str(engine),*args]
        proc=subprocess.run(argv,cwd=staged.cwd,env=env,text=True,capture_output=True,timeout=30,check=True)
        record['commands'].append({'argv':argv,'cwd':str(staged.cwd),'exit':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr})
    assert record['commands'][0]['stdout'].strip()=='0.1.51+engine'
    assert 'RESOLVED_CONTEXT' in record['commands'][1]['stdout']
    assert 'Cascade War Room' in record['commands'][1]['stdout']
    assert '#1a1d24' in record['commands'][2]['stdout']
    record['staged_bytes_match']=True
(out/'context.json').write_text(json.dumps(record,indent=2)+'\n')
