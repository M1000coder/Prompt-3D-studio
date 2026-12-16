"""Procedural mesh generation. Pure standard library, Y-up, metres."""
from __future__ import annotations
import math
from typing import Any

Vec = tuple[float, float, float]
Face = tuple[int, int, int]

def _box():
    v=[(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]
    f=[(0,1,2),(0,2,3),(5,4,7),(5,7,6),(4,0,3),(4,3,7),(1,5,6),(1,6,2),(3,2,6),(3,6,7),(4,5,1),(4,1,0)]
    return v,f

def _sphere(seg=24, rings=16):
    v=[(0,1,0)]; f=[]
    for i in range(1,rings):
        phi=math.pi*i/rings
        for j in range(seg):
            th=2*math.pi*j/seg
            v.append((math.sin(phi)*math.cos(th),math.cos(phi),math.sin(phi)*math.sin(th)))
    bottom=len(v); v.append((0,-1,0))
    for j in range(seg):
        f.append((0,1+(j+1)%seg,1+j))
    for i in range(rings-2):
        r0=1+i*seg; r1=r0+seg
        for j in range(seg):
            a=r0+j; b=r0+(j+1)%seg; c=r1+j; d=r1+(j+1)%seg
            f += [(a,c,b),(b,c,d)]
    last=1+(rings-2)*seg
    for j in range(seg):
        f.append((bottom,last+j,last+(j+1)%seg))
    return v,f

def _cylinder(seg=24, cone=False):
    v=[]; f=[]
    top_r=0.0 if cone else 1.0
    for y,r in [(-.5,1.0),(.5,top_r)]:
        for j in range(seg):
            th=2*math.pi*j/seg; v.append((r*math.cos(th),y,r*math.sin(th)))
    cb=len(v); v.append((0,-.5,0)); ct=len(v); v.append((0,.5,0))
    for j in range(seg):
        n=(j+1)%seg
        f += [(j,seg+j,n),(n,seg+j,seg+n),(cb,j,n)]
        if not cone: f.append((ct,seg+n,seg+j))
    return v,f

def _torus(seg=32, tube_seg=14, tube=.32):
    v=[]; f=[]
    for i in range(seg):
        u=2*math.pi*i/seg
        for j in range(tube_seg):
            w=2*math.pi*j/tube_seg; r=1+tube*math.cos(w)
            v.append((r*math.cos(u),tube*math.sin(w),r*math.sin(u)))
    for i in range(seg):
        for j in range(tube_seg):
            a=i*tube_seg+j; b=((i+1)%seg)*tube_seg+j; c=i*tube_seg+(j+1)%tube_seg; d=((i+1)%seg)*tube_seg+(j+1)%tube_seg
            f += [(a,b,c),(b,d,c)]
    return v,f

def _plane():
    return [(-.5,0,-.5),(.5,0,-.5),(.5,0,.5),(-.5,0,.5)],[(0,2,1),(0,3,2)]

def _pyramid():
    v=[(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5),(-.5,-.5,.5),(0,.5,0)]
    return v,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2),(0,2,1)]

def _lathe(profile, seg=28):
    v=[]; f=[]
    for r,y in profile:
        for j in range(seg):
            th=2*math.pi*j/seg; v.append((r*math.cos(th),y,r*math.sin(th)))
    for i in range(len(profile)-1):
        for j in range(seg):
            n=(j+1)%seg; a=i*seg+j; b=i*seg+n; c=(i+1)*seg+j; d=(i+1)*seg+n
            f += [(a,c,b),(b,c,d)]
    return v,f

def _capsule(seg=24):
    prof=[(.001,-1.0)]
    for i in range(1,6):
        a=-math.pi/2+math.pi*i/12; prof.append((math.cos(a),-.5+.5*math.sin(a)))
    prof.append((1.0,-.5)); prof.append((1.0,.5))
    for i in range(1,6):
        a=math.pi*i/12; prof.append((math.cos(a),.5+.5*math.sin(a)))
    prof.append((.001,1.0))
    return _lathe(prof,seg)

def _star(points=5, inner=.48, depth=.28):
    poly=[]
    for i in range(points*2):
        r=1 if i%2==0 else inner; a=math.pi/2+i*math.pi/points
        poly.append((r*math.cos(a),r*math.sin(a)))
    v=[(x,y,-depth/2) for x,y in poly]+[(x,y,depth/2) for x,y in poly]
    n=len(poly); f=[]
    for i in range(1,n-1): f += [(0,i+1,i),(n,n+i,n+i+1)]
    for i in range(n):
        j=(i+1)%n; f += [(i,j,n+j),(i,n+j,n+i)]
    return v,f

def local_mesh(obj: dict[str,Any], detail: int=2):
    kind=obj.get("kind","box"); p=obj.get("params",{})
    seg=[10,18,28,40][max(0,min(3,detail))]
    if kind=="box": return _box()
    if kind=="sphere": return _sphere(seg,max(6,seg*2//3))
    if kind=="cylinder": return _cylinder(seg)
    if kind=="cone": return _cylinder(seg,True)
    if kind=="torus": return _torus(seg,max(8,seg//2),float(p.get("tube",.32)))
    if kind=="plane": return _plane()
    if kind=="pyramid": return _pyramid()
    if kind=="capsule": return _capsule(seg)
    if kind=="star": return _star(int(p.get("points",5)))
    if kind=="vase":
        return _lathe([(.01,-.5),(.55,-.48),(.8,-.15),(.62,.22),(.38,.42),(.48,.5)],seg)
    if kind=="lathe":
        prof=[(float(r),float(y)) for r,y in p.get("profile",[(.01,-.5),(.7,-.2),(.7,.3),(.01,.5)])]
        return _lathe(prof,seg)
    return _box()

def _rot(v:Vec, deg):
    x,y,z=v; rx,ry,rz=[math.radians(float(a)) for a in deg]
    y,z=y*math.cos(rx)-z*math.sin(rx),y*math.sin(rx)+z*math.cos(rx)
    x,z=x*math.cos(ry)+z*math.sin(ry),-x*math.sin(ry)+z*math.cos(ry)
    x,y=x*math.cos(rz)-y*math.sin(rz),x*math.sin(rz)+y*math.cos(rz)
    return x,y,z

def world_mesh(obj: dict[str,Any], detail:int=2):
    verts,faces=local_mesh(obj,detail)
    sx,sy,sz=[float(x) for x in obj.get("scale",[1,1,1])]
    px,py,pz=[float(x) for x in obj.get("position",[0,0,0])]
    rot=obj.get("rotation_deg",[0,0,0])
    out=[]
    for x,y,z in verts:
        x,y,z=_rot((x*sx,y*sy,z*sz),rot)
        out.append((x+px,y+py,z+pz))
    return out,faces

def face_normal(a,b,c):
    ux,uy,uz=b[0]-a[0],b[1]-a[1],b[2]-a[2]
    vx,vy,vz=c[0]-a[0],c[1]-a[1],c[2]-a[2]
    nx,ny,nz=uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx
    l=math.sqrt(nx*nx+ny*ny+nz*nz) or 1.0
    return nx/l,ny/l,nz/l

def bounds(scene):
    pts=[]
    for o in scene.get("objects",[]):
        if o.get("group")=="environment": continue
        v,_=world_mesh(o,1); pts+=v
    if not pts: return {"min":[0,0,0],"max":[0,0,0],"size":[0,0,0]}
    mn=[min(p[i] for p in pts) for i in range(3)]; mx=[max(p[i] for p in pts) for i in range(3)]
    return {"min":mn,"max":mx,"size":[mx[i]-mn[i] for i in range(3)]}

# --- v2 masterclass geometry -------------------------------------------------
def _extrude(poly, depth=.3):
    cx=sum(p[0] for p in poly)/len(poly); cy=sum(p[1] for p in poly)/len(poly)
    v=[(x,y,-depth/2) for x,y in poly]+[(x,y,depth/2) for x,y in poly]+[(cx,cy,-depth/2),(cx,cy,depth/2)]; n=len(poly); f=[]
    for i in range(n):
        j=(i+1)%n; f += [(2*n,j,i),(2*n+1,n+i,n+j)]
    for i in range(n):
        j=(i+1)%n; f += [(i,j,n+j),(i,n+j,n+i)]
    return v,f

def _gear(teeth=12):
    poly=[]
    for i in range(teeth):
        for frac,r in [(0,.78),(.18,.78),(.30,1.0),(.58,1.0),(.70,.78)]:
            a=2*math.pi*(i+frac)/teeth; poly.append((r*math.cos(a),r*math.sin(a)))
    return _extrude(poly,.34)

def _prism():
    return _extrude([(-.5,-.5),(.5,-.5),(0,.5)],1.0)

def _arch(seg=24):
    # Half-torus standing in XY plane.
    v=[];f=[]; tube=.18; ts=10
    for i in range(seg+1):
        u=math.pi*i/seg
        for j in range(ts):
            w=2*math.pi*j/ts; r=1+tube*math.cos(w)
            v.append((r*math.cos(u),r*math.sin(u),tube*math.sin(w)))
    for i in range(seg):
        for j in range(ts):
            a=i*ts+j;b=(i+1)*ts+j;c=i*ts+(j+1)%ts;d=(i+1)*ts+(j+1)%ts
            f += [(a,b,c),(b,d,c)]
    return v,f

def _helix(seg=90):
    v=[];f=[]; tube=.09; ts=8
    for i in range(seg+1):
        t=i/seg; a=t*math.pi*6; cx,cz=.72*math.cos(a),.72*math.sin(a); cy=-.5+t
        for j in range(ts):
            w=2*math.pi*j/ts
            v.append((cx+tube*math.cos(w)*math.cos(a),cy+tube*math.sin(w),cz+tube*math.cos(w)*math.sin(a)))
    for i in range(seg):
        for j in range(ts):
            a=i*ts+j;b=(i+1)*ts+j;c=i*ts+(j+1)%ts;d=(i+1)*ts+(j+1)%ts
            f += [(a,b,c),(b,d,c)]
    return v,f

def _terrain(n=18, seed=7, amp=.32):
    v=[];f=[]
    for iz in range(n+1):
        for ix in range(n+1):
            x=ix/n-.5; z=iz/n-.5
            y=amp*(math.sin((x*3.1+seed)*2.2)*.45+math.cos((z*2.7-seed)*2.6)*.35+math.sin((x+z)*7+seed)*.2)
            y*=max(0,1-(abs(x)+abs(z))*1.15)
            v.append((x,y,z))
    for iz in range(n):
        for ix in range(n):
            a=iz*(n+1)+ix;b=a+1;c=a+n+1;d=c+1; f += [(a,c,b),(b,c,d)]
    return v,f

def _tube_curve(seg=48):
    # Gentle S-curve tube in XY plane.
    v=[];f=[]; tube=.14; ts=10
    for i in range(seg+1):
        t=i/seg; cx=-.8+1.6*t; cy=.45*math.sin(t*math.pi*2)
        for j in range(ts):
            w=2*math.pi*j/ts
            v.append((cx,cy+tube*math.sin(w),tube*math.cos(w)))
    for i in range(seg):
        for j in range(ts):
            a=i*ts+j;b=(i+1)*ts+j;c=i*ts+(j+1)%ts;d=(i+1)*ts+(j+1)%ts
            f += [(a,b,c),(b,d,c)]
    return v,f

def _disc(seg=32):
    return _lathe([(.01,-.04),(1,-.04),(1,.04),(.01,.04)],seg)

def _icosphere(sub=2):
    t=(1+math.sqrt(5))/2
    v=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    def norm(p):
        l=math.sqrt(sum(x*x for x in p)); return tuple(x/l for x in p)
    v=[norm(p) for p in v]
    for _ in range(sub):
        cache={}; nf=[]
        def mid(a,b):
            key=tuple(sorted((a,b)))
            if key not in cache:
                cache[key]=len(v); v.append(norm(tuple((v[a][i]+v[b][i])/2 for i in range(3))))
            return cache[key]
        for a,b,c in f:
            ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
            nf += [(a,ab,ca),(b,bc,ab),(c,ca,bc),(ab,bc,ca)]
        f=nf
    return v,f

def _rounded_box():
    # Sphere-cube blend approximation: subdivided box projected toward sphere.
    verts,faces=_icosphere(2); out=[]
    for x,y,z in verts:
        m=max(abs(x),abs(y),abs(z)) or 1
        bx,by,bz=x/m*.5,y/m*.5,z/m*.5
        out.append((bx*.62+x*.38,by*.62+y*.38,bz*.62+z*.38))
    return out,faces

_V2_KINDS={"gear","prism","arch","helix","terrain","tube","disc","icosphere","rounded_box"}
_orig_local_mesh=local_mesh
def local_mesh(obj, detail=2):  # noqa: F811 - v2 dispatch
    kind=obj.get("kind","box"); p=obj.get("params",{})
    seg=[10,18,28,40][max(0,min(3,detail))]
    if kind=="gear": return _gear(int(p.get("teeth",12)))
    if kind=="prism": return _prism()
    if kind=="arch": return _arch(seg)
    if kind=="helix": return _helix(max(36,seg*3))
    if kind=="terrain": return _terrain(max(8,seg//1),int(p.get("seed",7)),float(p.get("amp",.32)))
    if kind=="tube": return _tube_curve(max(24,seg*2))
    if kind=="disc": return _disc(seg)
    if kind=="icosphere": return _icosphere(max(0,min(3,detail)))
    if kind=="rounded_box": return _rounded_box()
    return _orig_local_mesh(obj,detail)

def smooth_normals(verts,faces):
    acc=[[0.0,0.0,0.0] for _ in verts]
    for a,b,c in faces:
        n=face_normal(verts[a],verts[b],verts[c])
        for i in (a,b,c):
            for k in range(3): acc[i][k]+=n[k]
    out=[]
    for n in acc:
        l=math.sqrt(sum(x*x for x in n)) or 1.0; out.append(tuple(x/l for x in n))
    return out

def box_uvs(verts):
    # Simple planar UVs from local XY, clamped to 0..1 (texture-ready).
    return [(max(0,min(1,x+.5)),max(0,min(1,y+.5))) for x,y,z in verts]

def triangle_count(obj,detail=2):
    return len(local_mesh(obj,detail)[1])


def _signed_volume(verts,faces):
    total=0.0
    for a,b,c in faces:
        ax,ay,az=verts[a]; bx,by,bz=verts[b]; cx,cy,cz=verts[c]
        total += ax*(by*cz-bz*cy)-ay*(bx*cz-bz*cx)+az*(bx*cy-by*cx)
    return total/6.0

_prev_local_mesh=local_mesh
def local_mesh(obj, detail=2):  # noqa: F811 - orientation guarantee
    verts,faces=_prev_local_mesh(obj,detail)
    # Drop degenerate triangles (duplicated poles/apex etc.)
    faces=[f for f in faces if len(set(f))==3 and
           sum((verts[f[0]][i]-verts[f[1]][i])**2 for i in range(3))>1e-12 and
           sum((verts[f[1]][i]-verts[f[2]][i])**2 for i in range(3))>1e-12]
    if obj.get("kind") not in ("plane","terrain"):
        vol=_signed_volume(verts,faces)
        if vol < -1e-9:
            faces=[(a,c,b) for a,b,c in faces]
    return verts,faces
