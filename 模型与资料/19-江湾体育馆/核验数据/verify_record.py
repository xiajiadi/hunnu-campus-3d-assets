"""江湾体育馆 R2.1 · 只读复核。Python 3.10+；--pixels 还需 Pillow。不访问网络，不修改文件。"""
from pathlib import Path,PurePosixPath
from hashlib import sha256
import sys,json,zipfile,zlib,struct
BLEND='19_湖南师范大学_江湾体育馆.blend'
SOURCE='江湾体育馆_源程序_可复建.zip'
MASTER='33e337cc4a85ca86c029b2a23889c7a265f230b8ff2b2adf2aac0cb71c08c940'
SRC_SHA='6e73428329d9a577a4388a3c58fb5e6d127a0a4c38b19229b33ef1fc6021f1a7'
VER='R2.1'
def must(ok,msg):
    if not ok:raise ValueError(str(msg))
def fh(p):
    h=sha256()
    with p.open('rb') as f:
        for q in iter(lambda:f.read(2**20),b''):h.update(q)
    return h.hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def rel(r):
    t=PurePosixPath(r)
    must(r==t.as_posix() and t.parts and not t.is_absolute() and '..' not in t.parts and ':' not in r and chr(92) not in r,(r,'unsafe'))
    return t
def verify_manifest(base):
    manifest=base/'SHA256SUMS.txt';rows=manifest.read_text('utf-8-sig').splitlines();seen=set()
    for line in rows:
        h,p=line.split('  ',1)
        f=base/rel(p)
        must(f.is_relative_to(base) and f.resolve().is_relative_to(base.resolve()) and p not in seen and f.is_file(),p)
        must(fh(f)==h,p);seen.add(p)
    must(BLEND in seen and SOURCE in seen and len(seen)>180,len(seen))
    return len(seen)
def internal_zip(src):
    with zipfile.ZipFile(src) as z:
        must(z.testzip() is None,'ZIP CRC')
        s=z.read('SHA256SUMS.txt').decode('utf-8-sig').splitlines()
        must(len(z.namelist())==len(s)+1==41,'ZIP file count')
        seen=set()
        for row in s:
            sig,n=row.split('  ',1);rel(n)
            must(sig==sha256(z.read(n)).hexdigest() and n not in seen,n);seen.add(n)
        return len(seen)
def verify_png(path,r,pixel=False):
    raw=path.read_bytes()
    must(sha256(raw).hexdigest()==r['sha'] and raw[:8]==b'\x89PNG\r\n\x1a\n',path.name)
    index=8;h=sha256();dims=None;count=0;camera=None
    while index+12<=len(raw):
        n=struct.unpack_from('>I',raw,index)[0]
        k=raw[index+4:index+8];v=raw[index+8:index+8+n]
        crc=struct.unpack_from('>I',raw,index+8+n)[0]
        must(crc==zlib.crc32(k+v)&0xffffffff,path.name+' CRC')
        if k==b'IHDR':dims=list(struct.unpack('>II',v[:8]))
        if k==b'IDAT':h.update(v);count+=1
        if k==b'tEXt' and v.startswith(b'Camera\0'):camera=v[7:].decode('utf8')
        index+=n+12
    must(k==b'IEND' and index==len(raw) and count and r['original_idat_sha']==h.hexdigest(),path.name+' IDAT')
    must(dims==r['wh']==r['nominal'] and camera==r['name'],path.name+' camera')
    if pixel:
        from PIL import Image
        with Image.open(path)as im:
            must(im.mode=='RGB' and sha256(im.tobytes()).hexdigest()==r['rgb_sha'],path.name+' RGB')
def verify_renderfiles(root,strict=True,pixel=False):
    q=root/'核验数据';t=q/'21_逐张原图与预览'
    frames=sorted(t.glob('*.json'))
    must(frames and (not strict or len(frames)==48),'48 images?')
    found=set();idx=set();size=0
    for p in frames:
        r=read(p);i=r['id']
        must(r['device']=='CPU' and r['percent']==100 and r['source_sha']==MASTER and r['id']==int(p.stem)==int(r['name'][:2]),i)
        must(r['original_idat_preserved'] and r['crc_original_verified'] and not i in idx and r['rgb_sha'] not in found,i)
        must(r['name']+'.png'==r['png'] and Path(r['png']).name==r['png'],i)
        verify_png(root/'实渲'/r['png'],r,pixel)
        thumb=root/'手机预览'/(r['name']+'.jpg')
        must(fh(thumb)==r['small_sha'] and max(r['small_wh'])==1600,i)
        if pixel:
            from PIL import Image
            with Image.open(thumb) as image:
                must(list(image.size)==r['small_wh'],thumb.name);image.load()
        found.add(r['rgb_sha']);idx.add(i);size+=r['wh'][0]*r['wh'][1]
    if strict:must(idx==set(range(1,49)),'camera omission')
    return dict(frames=len(found),pixels=size,decoded=pixel)
def verify_assets(root):
    q=root/'核验数据';meta=read(q/'00_单馆版本记录.json')
    must(meta['revision']==VER and meta['release_sha']==fh(root/BLEND)==MASTER,BLEND)
    must(fh(root/SOURCE)==SRC_SHA==meta['zip_source_sha'],SOURCE)
    must(all(meta['rebuild'].values()) and len(meta['rebuild'])==26,'rebuild')
    for key in ['master_record','replay_record']:
        checks=meta[key]['checks']
        must(len(checks)==38 and all(checks.values()),key)
    return internal_zip(root/SOURCE)
def validate(root,pixel=False):
    h=verify_manifest(root);s=verify_assets(root);r=verify_renderfiles(root,True,pixel)
    return dict(version=VER,files=h,source_checks=s,**r)
if __name__=='__main__':
    base=Path(__file__).resolve().parent.parent
    q=validate(base,'--pixels' in sys.argv)
    print('江湾体育馆 / 校验通过：',q,flush=True)

