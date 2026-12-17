"""只读检查四幅照片的同名点。Python 3.10+ / NumPy。默认只打印汇总；--out 指向一个空目录可另存报告。"""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import combinations
import argparse,csv,math,json,numpy as np
def load(p):return json.loads(p.read_text('utf-8-sig'))
def save(p,rows):
    with p.open('x',encoding='utf-8-sig',newline='')as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def unit(x):
    n=np.linalg.norm(x);assert n>1e-12
    return x/n
def angle(a,b):return math.degrees(math.acos(min(1.,abs(np.dot(a,b)))))
class Ray:
    def __init__(self,c,key,pt,wh,axis,XYZ):
        self.key=key;self.name=pt['key'];self.obs=np.array(pt['pixel']);self.fit=pt['fit'];self.wh=np.array(wh)
        cw=np.array(c['local_camera_to_unplaced_ENU']);self.eye=cw[:3,3];self.r=cw[:3,:3]
        corners=np.array(c['view_frame_camera'])
        assert c['type']=='PERSP' and np.ptp(corners[:,2])<1e-8
        lo=corners.min(axis=0);hi=corners.max(axis=0)
        self.k=self.r@np.array([[(hi[0]-lo[0])/wh[0],0,lo[0]],[0,(lo[1]-hi[1])/wh[1],hi[1]],[0,0,lo[2]]])
        self.ki=np.linalg.inv(self.k)
        self.dir=unit(self.k@np.r_[self.obs,1.])
        self.model=(axis@np.r_[np.array(XYZ)*[1,-1,1],1])[:3]
        self.pix=self.project(self.model)
        assert np.max(np.abs(self.pix-np.array(pt['blender_px'])))<.001
        self.err=np.linalg.norm(self.pix-self.obs)
    def project(self,q):
        b=self.ki@(q-self.eye)
        if abs(b[2])<1e-9:return np.full(2,np.nan)
        return b[:2]/b[2]
    def epipolar_line(self,b):
        normal=unit(np.cross(b.eye-self.eye,b.dir))
        line=self.k.T@normal
        line=line/np.linalg.norm(line[:2])
        # A second formulation intersects the projected line at two depths.
        m=np.r_[self.project(b.eye+b.dir*44.3),1.];n=np.r_[self.project(b.eye+b.dir*97.2),1.]
        l=np.cross(m,n);l=l/np.linalg.norm(l[:2])
        assert min(np.linalg.norm(l-line),np.linalg.norm(l+line))<.000001
        return line
def verify(qa):
    points=defaultdict(list)
    src=load(next(qa.glob('01_*.json')));a=load(next(qa.glob('24_*.json')))['camera'];co=load(next(qa.glob('08_*.json')))
    assert a['sha']==src['sha']
    for i,key in enumerate(['I251','I253','I255','N']):
        data=src['photo_projection'][key]
        for t in data['points']:points[t['key']].append(Ray(a['cameras'][i],key,t,data['photo_size'],np.array(src['axis_matrix']),co['points'][t['key']]))
    n=Counter(map(len,points.values()));assert sum(k*v for k,v in n.items())==166 and len(points)==84
    pairs=[];leave=[];exact=0.;small=0
    bypoint={};byangle=defaultdict(list)
    for point,rays in points.items():
        if len(rays)<2:continue
        assert len({r.key for r in rays})==len(rays)
        bypoint[point]=[]
        for a,b in combinations(rays,2):
            angles=angle(a.dir,b.dir)
            raw=[]
            for z,y in [(a,b),(b,a)]:
                L=z.epipolar_line(y)
                d=abs(L@np.r_[z.obs,1.])
                raw.append([float(d),float(d/z.wh[0]*100.)])
                # Projecting the same explicit model point to both views should lie on their shared epipolar line.
                direct=unit(y.model-y.eye)
                normal=unit(np.cross(y.eye-z.eye,direct))
                m=z.k.T@normal;m/=np.linalg.norm(m[:2]);err=abs(m@np.r_[z.pix,1.])
                exact=max(exact,err)
            largest=max(x[1]for x in raw)
            group=tuple((a.key,b.key));byangle[group].append(largest)
            bypoint[point].append(largest)
            pairs.append(dict(点号=point,照片A=a.key,照片B=b.key,在A中的角色='拟合' if a.fit else '留出',在B中的角色='拟合' if b.fit else '留出',A点至B反投线_原图像素=round(raw[0][0],4),B点至A反投线_原图像素=round(raw[1][0],4),折算至A图宽百分数=round(raw[0][1],5),折算至B图宽百分数=round(raw[1][1],5),两向最大图宽百分数=round(largest,5),成对直线锐角_度=round(angles,3)))
        if len(rays)<3:continue
        for a in rays:
            others=[b for b in rays if b!=a]
            span=max(angle(c.dir,b.dir)for c,b in combinations(others,2))
            ps=[np.eye(3)-np.outer(b.dir,b.dir)for b in others]
            N=sum(ps);rhs=sum((h@r.eye for h,r in zip(ps,others)))
            cond=np.linalg.cond(N)
            warn=''
            if span<12:warn='其余照片夹角不足12度'
            elif cond>=110:warn='方程条件数较大'
            pred=None
            if not warn:
                xyz=np.linalg.solve(N,rhs)
                if min((xyz-q.eye)@q.dir for q in rays)<=0:warn='交会点不在全部视野前方'
                else:pred=a.project(xyz)
            if warn:small+=1
            diff=np.linalg.norm(pred-a.obs) if pred is not None else None
            leave.append(dict(点号=point,被预测照片=a.key,其余照片='+'.join(b.key for b in others),此点原角色='拟合'if a.fit else '留出',其余照片最大锐角_度=round(span,3),条件数=round(cond,3),预测像素X=''if pred is None else round(pred[0],3),预测像素Y=''if pred is None else round(pred[1],3),预测与实拍距离_像素=''if diff is None else round(diff,3),预测偏移百分之图宽='' if diff is None else round(diff/a.wh[0]*100.,5),原模型实拍偏移_像素=round(a.err,3),不作预测原因=warn))
    pairs.sort(key=lambda x:-x['两向最大图宽百分数'])
    leave.sort(key=lambda x:-(x['预测偏移百分之图宽'] or -1))
    assert exact<1e-6
    s=dict(sha256=src['sha'],point_occurrences=166,different_keys=len(points),occurrence_histogram=n,shared=len(bypoint),triples=n[3]+n[4],pairs=len(pairs),repeat_predictions=len(leave)-small,skipped=small,median_pair_max_width_percent=float(np.median([x['两向最大图宽百分数']for x in pairs])),synthetic_max_pixel_residual=exact,directions=[dict(photos='/'.join(k),pairs=len(v),median_pct=float(np.median(v)),max_pct=float(max(v)))for k,v in byangle.items()])
    return s,pairs,leave
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--qa',type=Path,default=Path(__file__).resolve().parent.parent);parser.add_argument('--out',type=Path)
    ns=parser.parse_args();s,p,l=verify(ns.qa)
    print(json.dumps(s,ensure_ascii=False,indent=1))
    for z in p[:7]:print(z['点号'],z['照片A'],z['照片B'],z['两向最大图宽百分数'],z['成对直线锐角_度'])
    for z in l[:4]:print(z['点号'],z['被预测照片'],z['预测偏移百分之图宽'])
    if ns.out:
        dest=ns.out;dest.mkdir(exist_ok=True,parents=True);assert not list(dest.iterdir())
        save(dest/'01_双向移线距离.csv',p);save(dest/'02_余图预测.csv',l)
        (dest/'03_互验摘要.json').write_text(json.dumps(s,ensure_ascii=False,indent=1),'utf8')

