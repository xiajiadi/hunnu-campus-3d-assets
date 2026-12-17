import bpy,math,json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent;src=p/'JY54_projection_R01.blend';controls=json.loads((p/'controls.json').read_text('utf8'))
def fingerprint(strict=True):
 root=bpy.data.collections['JY54_ROOF_ONLY'];ms=sorted([a for a in root.all_objects if a.type=='MESH'],key=lambda o:o.name)
 print('n',len(ms),[(lib.name,lib.users) for lib in bpy.data.libraries])
 assert len(ms)==6 and (not strict or len(bpy.data.libraries)==0)
 assert not any(dat.library for dat in bpy.data.user_map().keys())
 assert all(c.hide_render and c.hide_viewport for c in root.children if c.name.startswith('03'))
 assert not [i for i in bpy.data.images if i.filepath]
 assert all(abs(v.co.z)<1e-10 for m in ms for v in m.data.vertices)
 assert all(f.normal.z>.999 for m in ms for f in m.data.polygons)
 A=sum(sum((f.area for f in m.data.polygons)) for m in ms)
 A0=controls['area_px']*controls['scale']**2;assert abs(A-A0)<.001,(A,A0)
 fprint=json.dumps([([tuple(v.co) for v in m.data.vertices],[(tuple(f.vertices),f.material_index) for f in m.data.polygons],[i.name for i in m.data.materials],tuple(t for row in m.matrix_world for t in row)) for m in ms])
 return dict(meshes=len(ms),faces=sum(len(m.data.polygons) for m in ms),external_libraries=len(bpy.data.libraries),abs_area_delta_sheet_only=abs(A-A0),sha256=hashlib.sha256(fprint.encode()).hexdigest())
bpy.ops.wm.open_mainfile(filepath=str(src));a=fingerprint()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.append(directory=str(src)+"/Collection/",filename="JY54_ROOF_ONLY",link=False,do_reuse_local_id=False);bpy.context.view_layer.update()
b=fingerprint(False);assert a["sha256"]==b["sha256"]
from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
 tmpsrc=Path(tmp)/'append_check.blend'
 bpy.ops.wm.save_as_mainfile(filepath=str(tmpsrc),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(tmpsrc));c=fingerprint();assert a==c
print(json.dumps(dict(native=a,append=b,reopen=c)))
