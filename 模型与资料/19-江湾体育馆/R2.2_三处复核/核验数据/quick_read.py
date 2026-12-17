"""已交付单馆的 Blender 空进程只读检查。需显式 --python 执行，不保存，不设设备。"""
from pathlib import Path
import bpy,hashlib,numpy as np,json
p=Path(bpy.data.filepath);q=p.parent/'核验数据'
def load(n):return json.loads((q/n).read_text('utf-8-sig'))
summary=load('00_验收汇总.json');change=load('01_子版差异.json');src=load('05_现场景与灯光.json')
sha=hashlib.sha256(p.read_bytes()).hexdigest();assert sha==summary['source']==src['sha']==change['revision_sha']
g=bpy.data.collections['07｜湖南师大 · 江湾体育馆（独立外壳）']
obs={i.name for i in g.all_objects if i.type=='MESH'}
actual={i.name for i in bpy.data.objects if i.type=='MESH'}
assert len(obs)==527 and len(list(g.children_recursive))==36
assert actual==set(src['mesh']) and not bpy.data.libraries
assert len(bpy.data.scenes)==48 and len(bpy.data.cameras)==48 and len(bpy.data.lights)==10
assert not any(x.library for x in bpy.data.objects)
assert len([im for im in bpy.data.images if im.packed_file])==1
assert not any(im.source=='FILE'and not im.packed_file for im in bpy.data.images)
def fp(mesh):
 h=hashlib.sha256()
 for items,k,n,typ in [(mesh.vertices,'co',3,np.float32),(mesh.loops,'vertex_index',1,np.int32),(mesh.polygons,'loop_start',1,np.int32),(mesh.polygons,'material_index',1,np.int32)]:
    a=np.empty(n*len(items),dtype=typ);items.foreach_get(k,a)
    if n>1:a=a.reshape((-1,n))
    h.update(str(a.shape).encode());h.update(a.tobytes())
 return h.hexdigest()
tab={}
for key,sig in src['mesh'].items():
 o=bpy.data.objects[key];n=o.data.name
 if n not in tab:tab[n]=fp(o.data)
 assert tab[n]==sig and [x.name for x in o.data.materials]==src['materials'][key],key
assert all(x['ob']in actual for x in change['added'])
assert bpy.context.window.scene.name.startswith('42  ')
assert summary['assembly']==summary['absolute_z']==None
print('OK | R2.2 | %d / %d meshes | 48 cameras | no links | SHA-256 %s'%(len(obs),len(actual),sha),flush=True)

