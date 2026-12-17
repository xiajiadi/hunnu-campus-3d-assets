"""以同一 Blender 5.2.2 重新打开和执行源码中的检查后，在两个输出目录间比对。只读，不依赖网络。"""
import sys,json
from pathlib import Path
if len(sys.argv)!=3:raise SystemExit('python compare_source.py <原核验输出目录> <复建核验输出目录>')
p,r=map(Path,sys.argv[1:])
def j(d,f):return json.loads((d/f).read_text('utf-8-sig'))
a=j(p,'qa1.json');b=j(r,'qa1.json');c=j(p,'check/ap0.json');d=j(r,'check/ap0.json')
tests={k:a[k]==b[k]==c[k]==d[k]for k in ['geometry','topology','objects','shaders','axis_matrix','fingerprints']}
tests.update({k:a[k]==b[k] for k in ['extras','checks','diagnostics','photo_projection','summary']})
tests['geometry_success']=all(all(m['checks'].values())and not m['defects'] for m in [a,b,c,d])
x,y=[j(t,'evaluated.json')for t in (p,r)];tests['modifiers']=not x['defects'] and not y['defects'] and x['total']==y['total']
x,y=[j(t,'check/assembly.json')for t in (p,r)]
tests['move_return']=x['trial']['vertices_world_sha']==y['trial']['vertices_world_sha'] and max(z['max_shift_err_m'] for z in (x,y))<.00006 and all(z['reopen_matches_trial']and z['reset_matches_unmoved'] for z in (x,y))
tests['views']=j(p,'check/views.json')['views']==j(r,'check/views.json')['views']
x,y=[j(t,'scene22.json')for t in (p,r)]
for k in ['mesh','materials','properties','lamps','live_lamps','hdr','world','scenes','shaders','topo']:
    tests['scene_'+k]=x[k]==y[k]
tests['visible_bounding_hits']=all(j(t,'coface.json')['count']==0 for t in (p,r))
fail=[k for k,v in tests.items()if not v]
print('检查',len(tests),'未通过',fail)
if fail:raise SystemExit(1)

