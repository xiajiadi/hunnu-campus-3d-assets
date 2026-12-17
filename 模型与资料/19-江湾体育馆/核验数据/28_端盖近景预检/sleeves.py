# -*- coding: utf-8 -*-
"""R2.1 静帧资产不动。可选装配预检：只针对干净副本、只处理四处收口。
在空场景追加唯一的 07 集合并确认其余对象均为空后，执行此脚本默认仅读。
若主动准备近距离实时版本，可在该副本的文本编辑器里将 PREVIEW_IN_MEMORY 改成 True 再运行。
脚本不保存文件、不写偏好、不联网；同一副本已经做过此处理时会拒绝重复执行。
"""
from pathlib import Path
import bpy,hashlib,sys,json,bmesh
import numpy as np
PREVIEW_IN_MEMORY=False
EXPECTED={
'北坡 1 · 白色护板':'3230f2fa35a86ad623ef3c98d2a2c11500806e71e7226c586b2e817a00fc1ac2',
'北坡 4 · 白色护板':'3437889869186069b6409cb24059eabe7b07fe051133c6e6da2fc5d2a0a7f2bb',
'南坡 1 · 白色护板':'ca50c29be424c67460d7883d2ed4a36474408decb83f1b729743695b2e08f94b',
'南坡 4 · 白色护板':'2a213598d333ad4ed0b5cadbb4a80bf0239bfc4c551c9ba81e1c268857a86a7c'}
TITLE='07｜湖南师大 · 江湾体育馆（独立外壳）'
def ensure(condition,note):
    if not condition:raise RuntimeError(note)
def fetch(x,prop,w,typ=np.int32):
    d=np.empty(len(x)*w,typ);x.foreach_get(prop,d);return d.reshape(-1,w) if w>1 else d
def fingerprint(md):
    h=hashlib.sha256()
    for x in [fetch(md.vertices,'co',3,np.float32),fetch(md.loops,'vertex_index',1),fetch(md.polygons,'loop_start',1),fetch(md.polygons,'material_index',1)]:
        h.update(str(x.shape).encode());h.update(x.tobytes())
    return h.hexdigest()
def topology(md):
    b=bmesh.new();b.from_mesh(md)
    fail=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)+sum(not x.is_manifold for x in b.verts)+sum(f.calc_area()<=1e-12 for f in b.faces)
    b.free()
    ensure(not fail,'发现非流形或异常小面')
    return [len(md.vertices),len(md.polygons)]
def trial(apply=False):
    ensure(len(bpy.data.scenes)==1 and len(bpy.data.objects)==445 and len(bpy.data.cameras)==len(bpy.data.lights)==0,'仅对独立追加后的单层干净空场副本执行，不处理主工程、母版或校园总图。')
    col=bpy.data.collections.get(TITLE)
    ensure(col and not col.library and len(col.all_objects)==445,'主体集合未独立追加')
    jobs=[]
    for name,expected in EXPECTED.items():
        ob=col.all_objects.get(name)
        ensure(ob and ob.type=='MESH' and ob.mode=='OBJECT' and not ob.library and not ob.data.library and ob.data.users==1,name+' 不是本地独立可编辑网格')
        md=ob.data;ensure(fingerprint(md)==expected,name+'：不是未修改的 R2.1 资产，停止处理。')
        before=fetch(md.vertices,'co',3,np.float32);u=before[-8:].astype(float)
        axis=u[3]-u[0];l=np.linalg.norm(axis);v=u[1]-u[0]
        ensure(abs(l-.303)<.000008 and abs(np.linalg.norm(v)-.022)<.000008 and abs(axis[2])<.000005,'收口形状不符')
        ensure(np.max(np.abs(u[:4,:2]-u[4:,:2]))<.000008 and min(u[4:,2])>.9 and max(u[:4,2])<.009,'折边上下不对应')
        n=axis/l
        d=(u-u.mean(axis=0))@n
        ensure(np.all(np.abs(np.abs(d)-.1515)<.000009),'盖宽不符')
        v=u+np.sign(d)[:,None]*.0024*n[None,:]
        after=before.copy();after[-8:]=v.astype('f')
        mx=float(np.max(np.linalg.norm(after-before,axis=1)))
        ensure(.002396<=mx<=.002405 and np.all(after[:,2]==before[:,2]),'非预期位移')
        jobs.append((md,before,after,dict(name=name,before=expected,bounds_before=topology(md),width_before_m=l,width_after_m=float(np.linalg.norm(v[3]-v[0])),max_motion_m=mx)))
    if apply:
        try:
            for md,before,after,info in jobs:
                md.vertices.foreach_set('co',after.ravel());md.update()
                info['after']=fingerprint(md);info['bounds_after']=topology(md)
            bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
            for md,_,__,info in jobs:
                ob=col.all_objects[info['name']].evaluated_get(dg)
                e=ob.to_mesh()
                try:info['evaluated']=topology(e)
                finally:ob.to_mesh_clear()
        except Exception:
            for md,before,after,info in jobs:
                md.vertices.foreach_set('co',before.ravel());md.update()
            bpy.context.view_layer.update();raise
    return dict(asset=TITLE,mode='副本内存试验' if apply else '只读预检',saved=False,shift_per_side_mm=2.4,total_affected_vertices=32,parts=[j[-1] for j in jobs])
if __name__=='__main__':
    print(json.dumps(trial(PREVIEW_IN_MEMORY),ensure_ascii=False,indent=2))

