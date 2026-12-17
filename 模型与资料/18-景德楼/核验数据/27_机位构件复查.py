# 用 Blender 读入单体后运行，-- 指定输出目录（默认脚本同目录），不保存 .blend。
# 命令示例：& $bl --background --factory-startup --threads 8 ..\18_湖南师范大学_景德楼.blend --python-exit-code 1 --python 27_机位构件复查.py -- .
# 表上的数字指相机视锥内规则点的首次建筑几何命中，不是精确像素率、还原率或实测覆盖；透明物也算命中。
from pathlib import Path
from collections import defaultdict,Counter
import sys,math,json,csv,hashlib,bpy
from mathutils import Vector as V
args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
folder=Path(args[0])if args else Path(__file__).resolve().parent
assert folder.is_dir()
src=Path(bpy.data.filepath);sha=hashlib.sha256(src.read_bytes()).hexdigest()
first=bpy.context.scene.name
asset='16｜湖南师大 · 景德楼（独立外壳）'
groups=defaultdict(list);records=[];states=[];details={}
for s in bpy.data.scenes:
 v=s.view_layers[0].layer_collection.children[asset];camera=s.camera
 m=camera.matrix_world.copy();frame=[x.copy()for x in camera.data.view_frame(scene=s)]
 ids=tuple(sorted(x.name[:2]for x in v.children if x.exclude))
 groups[ids].append((s.name,int(s.name[:2]),m,frame,camera.data.type,s.render.resolution_x,s.render.resolution_y,camera.data.clip_start,camera.data.clip_end))
assert len(bpy.data.scenes)==48
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(src),link=False)as (a,b):b.collections=[asset]
C=b.collections[0];s=bpy.context.scene;s.collection.children.link(C);bpy.context.view_layer.update()
objects=[o for o in C.all_objects if o.type=='MESH']
def phase(o):return o.users_collection[0].name[:2]
totals={};names={};count=Counter()
deps=bpy.context.evaluated_depsgraph_get()
for o in objects:
 n=phase(o);label=o.users_collection[0].name
 total=len(o.evaluated_get(deps).data.loop_triangles)
 totals[n]=totals.get(n,0)+total;names[n]=label;count[n]+=1
assert sum(totals.values())==2029144
for exclude,scenes in groups.items():
 for o in objects:o.hide_set(phase(o) in exclude)
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 visible={n:k for n,k in totals.items() if n not in exclude}
 states.append(dict(excluded=list(exclude),triangles=sum(visible.values()),mesh_objects=sum(count[n]for n in visible),scenes=sorted(i for _,i,*_ in scenes)))
 for name,i,m,frame,typ,w,h,near,far in scenes:
  a=min(v.x for v in frame);b=max(v.x for v in frame);c=min(v.y for v in frame);d=max(v.y for v in frame);z=frame[0].z
  nx=87;ny=max(round(h/w*nx),38)
  hits=Counter();seen=Counter();depth=[];miss=0
  rot=m.to_3x3();dir0=rot@V((0,0,-1))
  for y in range(ny):
   Y=d-(d-c)*(y+.5)/ny
   for x in range(nx):
    X=a+(b-a)*(x+.5)/nx
    if typ=='ORTHO':p=m@V((X,Y,0));v=dir0
    else:p=m.translation;v=(rot@V((X,Y,z))).normalized()
    cut=dir0.dot(v)
    hit,q,no,face,o,mat=s.ray_cast(dg,p+v*(near/cut),v,distance=(far-near)/cut)
    if not hit:miss+=1;continue
    n=phase(o)
    assert n not in exclude,(name,n,exclude,o.name)
    hits[n]+=1;seen[o.name]+=1;depth.append(round((q-p).length,5))
  assert sum(hits.values())>0
  details[str(i)]=dict(name=name,nx=nx,ny=ny,excluded=exclude,miss=miss,groups=hits,seen=seen,nearest_m=min(depth),farthest_m=max(depth))
  top=hits.most_common(3)
  records.append({'机位':i,'名称':name,'规则取样':nx*ny,'命中楼体':sum(hits.values()),'推定窗组命中':sum(hits[k]for k in hits if 50<=int(k)<=56),'可减瓦组命中':sum(hits[k]for k in hits if 45<=int(k)<=48),'视锥内网格对象命中数':len(seen),'可见层总三角面':sum(visible.values()),'首要命中组':' / '.join(names[k]+' '+str(n)for k,n in top),'未参与图层':','.join(exclude)or'无'})
  print('CAM',i,len(seen),sum(hits.values()),top,flush=True)
assert len(records)==48
assert not details['37']['groups']['50'] and not details['45']['groups']['53']
assert sum(details['27']['groups'][str(n)] for n in range(50,57))>0 and sum(details['27']['groups'][str(n)]for n in range(45,49))>0
proof=dict(sha256=sha,initial_scene=first,read_only=hashlib.sha256(src.read_bytes()).hexdigest()==sha,method='从已存 48 个摄影场景读取有效视锥和近远平面，复制留存参数后清成空场、追加外壳。按原图层显隐在规则网格中心采样首次几何命中，不含树景与地面，不计玻璃折射、景深或透射；数量不能解释为像素精度或实测还原率。计数按修改器后物件累计，图层总量是整个楼体，不限于视锥。',groups=names,by_layer_triangles=totals,visibility_sets=states,details=details)
(folder/'27_机位构件复查.json').write_text(json.dumps(proof,ensure_ascii=False,indent=1),'utf8')
with (folder/'28_机位首层命中与显隐负荷.csv').open('w',encoding='utf-8-sig',newline='')as f:
 z=csv.DictWriter(f,fieldnames=records[0].keys());z.writeheader();z.writerows(sorted(records,key=lambda q:q['机位']))
print('STATES',first,states,flush=True)
