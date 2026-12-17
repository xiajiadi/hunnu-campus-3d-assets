# coding: utf-8
"""Rebuild: blender -b --factory-startup --python-exit-code 1 -P roof.py
Creates a separate, zero-elevation diagram from hand-read control points, no imagery."""
import os,sys,math,hashlib,json,csv
from pathlib import Path
import bpy
from mathutils import Vector
BASE=Path(__file__).resolve().parent
dest=BASE/'JY54_projection_R01.blend'
if dest.exists(): raise RuntimeError('To keep the original, run this script in an empty copy folder.')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.name='JY54 | projection only'
scene.unit_settings.system='METRIC'
z19=2*math.pi*6378137*math.cos(math.radians(28.1894))/(256*2**19)
def corner(p):return ((p[0]-179)*z19,(296-p[1])*z19,0)
def coll(name,parent=None):
 c=bpy.data.collections.new(name); (parent or scene.collection).children.link(c);return c
def mat(name,color):
 m=bpy.data.materials.new(name);v=[int(color[i:i+2],16)/255 for i in (0,2,4)]
 v=[((a+.055)/1.055)**2.4 if a>.04045 else a/12.92 for a in v]+[1]
 m.diffuse_color=v;m.use_nodes=True;m.node_tree.nodes.clear()
 n=m.node_tree.nodes.new('ShaderNodeOutputMaterial'); e=m.node_tree.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=v;m.node_tree.links.new(e.outputs[0],n.inputs[0]);return m
palette=[mat('JY54 / '+n,x) for n,x in [('01 court zone','BE9872'),('02 northern','D0D9D7'),('03 join','334E5A'),('04 corner','7E837E'),('05 inner edge','56787D'),('06 rib','88ADAF'),('07 stripe','65989F'),('08 band','346372'),('09 bright','A6C4C3'),('10 east lip','8D9892'),('11 historical','FFEDBF'),('12 break','E9DFD1')]]
root=coll('JY54_ROOF_ONLY'); c0=coll('01 | 2025 common outline',root);c1=coll('02 | 2025 east appearance',root)
hist=coll('03 | 2018 grid hypothesis OFF',root);rig=coll('90 | ortho proof only')
root['status']='Independent roof projection study only. Unlocated. Do not merge.'
root['sheet']='z19 origin tile 426626,219325 | u right v down | 2025-08-29'
root['unit']='image-equivalent m per pixel (not an as-built scale)'
root['pitch']='unknown';root['height']='unknown';root['projection_scale']=z19
root['site_mapping']='none';root['accepted_for_assembly']=False
pts={'A':(90,220),'B':(122,219),'C':(208.5,211.5),'D':(242,211),'E':(263.5,212),'F':(265,252),'G':(269,378),'H':(235,380),'I':(181,381),'J':(177,309),'K':(130,310),'L':(91,264),'M':(123,241.5),'N':(211,238),'O':(218.5,237.5),'P':(219,251),'Q':(227,251),'R':(244,251.53125),'S':(259,252),'T':(265.5,378.2)}
def path(ids):return [pts[x] for x in ids]
outline=path('ABCDEFGTHIJKL')
def signed(poly):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))*.5
def mesh(name,rows,collection,source):
 vertices=[]; indices={};faces=[];mats=[]; area=0
 for poly,id in rows:
  ar=signed(poly)
  assert ar>0,(name,ar)
  area+=ar
  face=[]
  for q in reversed(poly):
   key=tuple(round(a,6) for a in q)
   if key not in indices:indices[key]=len(vertices);vertices.append(corner(q))
   face.append(indices[key])
  faces.append(face); mats.append(id)
 data=bpy.data.meshes.new(name); data.from_pydata(vertices,[],faces);data.update()
 assert not data.validate()
 slots=sorted(set(mats))
 for m in slots:data.materials.append(palette[m])
 for f,m in zip(data.polygons,mats): f.material_index=slots.index(m);assert f.normal.z>.999
 obj=bpy.data.objects.new(name,data);collection.objects.link(obj)
 obj['evidence']=source;obj['pixel_area_for_QA_only']=area;obj['not_a_wall_footprint']=True
 return area
pieces=[('01 inner · chamfer and recess','ABMNOPQHIJKL',0),('02 pale north strip','BCNM',1),('03 northeast shade','CDRQPON',2),('04 eastern return','DEFSR',3),('05 edge · east','SFGT',9)]
total=sum(mesh(n,[(path(p),m)],c0,'2025 appearance key; shade is tonal only: '+p) for n,p,m in pieces)
def interp(a,b,t):return tuple(i+(j-i)*t for i,j in zip(a,b))
# Explicitly measured visual samples, not engineering members or modules.
def patch(a,b,c,d,x,y):
 return interp(interp(pts[a],pts[b],x),interp(pts[d],pts[c],x),y)
def make_grid(name,ids,xs,ys,fun):
 rows=[];a,b,c,d=ids
 def val(x,y):return patch(a,b,c,d,x,y)
 for i,(xl,xr) in enumerate(zip(xs,xs[1:])):
  for j,(yt,yb) in enumerate(zip(ys,ys[1:])):
   rows.append(([val(xl,yt),val(xr,yt),val(xr,yb),val(xl,yb)],fun(i,j)))
 return mesh(name,rows,c1,'2025 tone profile only; no engineering module count: '+ids)
# One continuous strip including the shade gradient and eastern striations.
xs0=[0,8.5,11.8,13.6,14.45,16.35,17.1,19.45,20.25,22.65,23.45,25.85,26.65,29.15,30,32]
ys0=[0,7.8,9,23.0,24.2,39,40.45,54.5,56.0,69.0,70.5,84.2,85.5,99.1,100.5,118.9,120.1,127]
def pat(i,j):
 if i==0:return 4
 if i==1:return 7
 if i in [3,5,7,9,11,13]:return 7 if j%2 else 6
 if j%2:return 7
 return [5,8,5,8,5][i%5]
total+=make_grid('06 eastern striations · image only','QSTH',[x/32 for x in xs0],[y/127 for y in ys0],pat)
# Separate temporal guide – dashed 2018 cues; planar curve, excluded from the current sheet and all exports.
hist.hide_render=True;hist.hide_viewport=True
e18=[(82,215),(249,205),(257,373),(172,377),(168,305),(121,305),(84,259)]
e25=[pts[i] for i in 'AEGIJKL']
dx=sorted([q[0]-p[0] for p,q in zip(e18,e25)])[3]
dy=sorted([q[1]-p[1] for p,q in zip(e18,e25)])[3]
segments=[((112,270),(219,267)),((130,302),(216,299)),((161,336),(220,334)),((144,241),(146,299)),((168,239),(170,304)),((193,236),(196,372))]
cu=bpy.data.curves.new('2018 reading, optional only','CURVE');cu.dimensions='3D';cu.bevel_depth=.073;cu.bevel_resolution=0;cu.materials.append(palette[10])
for u,v in segments:
 for i in range(0,21,2):
  s=cu.splines.new('POLY');s.points.add(1)
  for q,k in zip(s.points,[i,i+1]):
   x,y=interp(u,v,k/21);q.co=(*corner((x+dx,y+dy))[:2],.015,1)
obj=bpy.data.objects.new('H18 | aligned 2018 visible lines · OFF',cu);hist.objects.link(obj);obj['display_Z_m']='0.015, annotation only';obj.hide_render=True
obj['note']='optional historical marks, no current interpretation'
assert abs(total-signed(outline))<1e-5,(total,signed(outline))
cam=bpy.data.cameras.new('Plan camera');cam.type='ORTHO';cam.ortho_scale=54
co=bpy.data.objects.new('Plan camera',cam);co.location=(0,0,72);rig.objects.link(co);scene.camera=co
world=bpy.data.worlds.new('Paper');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.94,.94,.94,1);scene.world=world
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False
scene.render.resolution_percentage=100;scene.render.resolution_x=1560;scene.render.resolution_y=1560;scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.filepath='//JY54_ortho.png';scene.view_settings.view_transform='Standard'
scene.render.threads_mode='FIXED';scene.render.threads=2
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   view=a.spaces.active
   view.clip_end=2000;view.region_3d.view_perspective='ORTHO';view.region_3d.view_rotation=(1,0,0,0);view.region_3d.view_distance=67
   view.shading.type='SOLID';view.shading.color_type='MATERIAL';view.shading.light='FLAT';view.overlay.show_overlays=False
txt=bpy.data.texts.new('00_请先读.txt')
txt.write('佳园食堂 #54 北栋候选 | 仅屋面影像投影与分带\n无立面、无总高、未落位。不要并入校园。\nJY54_ROOF_ONLY 可整组追加、关闭。仅 01/02 默认显示；03 历史线只作关闭的图注。\n顶视图：数字键盘 7；所有正式面共面，图示色不是实测材质。详细依据见同目录。\n')
cfg=dict(scale=z19,center=[179,296],points=pts,outline=outline,common18=e18,common25=e25,medianShift=[dx,dy],residuals=[[q[0]-p[0]-dx,q[1]-p[1]-dy]for p,q in zip(e18,e25)],segments18=segments,east_profiles=[xs0,ys0],pieces=pieces,area_px=total,geometry_only=True,world_position=None,site_elevation=None)
(BASE/'controls.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
with (BASE/'control_points.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['point','2025_x_px','2025_y_px','drawing_x_m','drawing_y_m','site_Z','2018_x_px','2018_y_px'])
 for k,p in pts.items():w.writerow([k,*p,*[round(a,3) for a in corner(p)[:2]],'',*(e18['AEGIJKL'.index(k)] if k in 'AEGIJKL' else ['',''])])
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
print('OK ',total,root.name)
