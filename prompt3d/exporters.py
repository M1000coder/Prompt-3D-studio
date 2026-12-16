"""OBJ, STL, glTF/GLB and Blender-script exporters (stdlib only)."""
from __future__ import annotations
import base64, json, struct
from .geometry import world_mesh, face_normal

def _safe(name): return "".join(c if c.isalnum() or c in "-_" else "_" for c in name) or "object"

def export_obj(scene, detail=2)->bytes:
    lines=["# Prompt 3D Studio - original procedural scene",f"# {scene.get('title','scene')}"]
    offset=1
    for obj in scene["objects"]:
        verts,faces=world_mesh(obj,detail); r,g,b=obj["color"]
        lines.append(f"o {_safe(obj['group'])}_{_safe(obj['name'])}")
        lines += [f"v {x:.6f} {y:.6f} {z:.6f} {r:.4f} {g:.4f} {b:.4f}" for x,y,z in verts]
        lines += [f"f {a+offset} {b+offset} {c+offset}" for a,b,c in faces]
        offset+=len(verts)
    return ("\n".join(lines)+"\n").encode()

def export_stl(scene, detail=2)->bytes:
    lines=[f"solid {_safe(scene.get('title','scene'))}"]
    for obj in scene["objects"]:
        verts,faces=world_mesh(obj,detail)
        for a,b,c in faces:
            n=face_normal(verts[a],verts[b],verts[c])
            lines.append(f" facet normal {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}\n  outer loop")
            for i in (a,b,c): lines.append(f"   vertex {verts[i][0]:.6f} {verts[i][1]:.6f} {verts[i][2]:.6f}")
            lines.append("  endloop\n endfacet")
    lines.append(f"endsolid {_safe(scene.get('title','scene'))}")
    return ("\n".join(lines)+"\n").encode()

def _gltf_dict(scene, detail=2):
    binary=bytearray(); views=[]; accessors=[]; meshes=[]; nodes=[]; materials=[]; mat_index={}
    def add_view(data,target):
        while len(binary)%4: binary.append(0)
        off=len(binary); binary.extend(data); views.append({"buffer":0,"byteOffset":off,"byteLength":len(data),"target":target}); return len(views)-1
    def material(obj):
        m=obj.get("material",{}); key=(tuple(obj["color"]),m.get("roughness",.55),m.get("metallic",.05),tuple(m.get("emissive",[0,0,0])),m.get("alpha",1))
        if key in mat_index: return mat_index[key]
        alpha=float(m.get("alpha",1))
        lin=[(c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4) for c in obj["color"]]
        mat={"name":f"mat_{len(materials)}","pbrMetallicRoughness":{"baseColorFactor":[*lin,alpha],
             "roughnessFactor":float(m.get("roughness",.55)),"metallicFactor":float(m.get("metallic",.05))},
             "emissiveFactor":list(m.get("emissive",[0,0,0])),"doubleSided":True}
        if alpha<1: mat["alphaMode"]="BLEND"
        materials.append(mat); mat_index[key]=len(materials)-1; return mat_index[key]
    for obj in scene["objects"]:
        verts,faces=world_mesh(obj,detail)
        pos=[]; nor=[]; idx=[]
        for a,b,c in faces:
            n=face_normal(verts[a],verts[b],verts[c]); base=len(pos)//3
            for i in (a,b,c): pos.extend(verts[i]); nor.extend(n)
            idx.extend([base,base+1,base+2])
        pv=add_view(struct.pack("<"+ "f"*len(pos),*pos),34962)
        nv=add_view(struct.pack("<"+ "f"*len(nor),*nor),34962)
        iv=add_view(struct.pack("<"+ "I"*len(idx),*idx),34963)
        xs=pos[0::3]; ys=pos[1::3]; zs=pos[2::3]
        accessors.append({"bufferView":pv,"componentType":5126,"count":len(pos)//3,"type":"VEC3",
                          "min":[min(xs),min(ys),min(zs)],"max":[max(xs),max(ys),max(zs)]})
        accessors.append({"bufferView":nv,"componentType":5126,"count":len(nor)//3,"type":"VEC3"})
        accessors.append({"bufferView":iv,"componentType":5125,"count":len(idx),"type":"SCALAR"})
        pa,na,ia=len(accessors)-3,len(accessors)-2,len(accessors)-1
        meshes.append({"name":f"{obj['group']} {obj['name']}","primitives":[{"attributes":{"POSITION":pa,"NORMAL":na},"indices":ia,"material":material(obj),"mode":4}]})
        nodes.append({"name":f"{obj['group']} - {obj['name']}","mesh":len(meshes)-1})
    gltf={"asset":{"version":"2.0","generator":"Prompt 3D Studio"},"scene":0,
          "scenes":[{"name":scene.get("title","scene"),"nodes":list(range(len(nodes)))}],
          "nodes":nodes,"meshes":meshes,"materials":materials,"accessors":accessors,"bufferViews":views,
          "buffers":[{"byteLength":len(binary)}]}
    return gltf,bytes(binary)

def export_gltf(scene, detail=2)->bytes:
    gltf,binary=_gltf_dict(scene,detail)
    gltf["buffers"][0]["uri"]="data:application/octet-stream;base64,"+base64.b64encode(binary).decode()
    return json.dumps(gltf,indent=2).encode()

def export_glb(scene, detail=2)->bytes:
    gltf,binary=_gltf_dict(scene,detail)
    js=json.dumps(gltf,separators=(",",":")).encode(); js+=b" "*((4-len(js)%4)%4)
    binary+=b"\0"*((4-len(binary)%4)%4)
    total=12+8+len(js)+8+len(binary)
    return struct.pack("<III",0x46546C67,2,total)+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(binary),0x004E4942)+binary

def export_blender(scene)->bytes:
    payload=json.dumps(scene,indent=2)
    script=f'''# Prompt 3D Studio -> Blender
# Open Blender > Scripting > Open this file > Run Script (Alt+P).
# Original procedural scene. No external assets. Safe to re-run: it creates a new collection.
import bpy, json, math, base64
SCENE = json.loads(r\'\'\'{payload}\'\'\')
collection = bpy.data.collections.new("Prompt 3D Studio")
bpy.context.scene.collection.children.link(collection)

def material(obj):
    name = "P3D_" + "_".join(str(round(c,3)) for c in obj["color"])
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        m = obj.get("material", {{}})
        bsdf.inputs["Base Color"].default_value = (*obj["color"], m.get("alpha", 1.0))
        bsdf.inputs["Roughness"].default_value = m.get("roughness", 0.55)
        bsdf.inputs["Metallic"].default_value = m.get("metallic", 0.05)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*m.get("emissive", [0,0,0]), 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 1.5 if any(m.get("emissive", [])) else 0.0
    if obj.get("material", {{}}).get("alpha", 1.0) < 1:
        mat.surface_render_method = "BLENDED" if hasattr(mat, "surface_render_method") else mat.blend_method
    return mat

def add(obj):
    kind, pos, scale = obj["kind"], obj["position"], obj["scale"]
    # Studio is Y-up; Blender is Z-up: (x, y, z) -> (x, -z, y)
    loc = (pos[0], -pos[2], pos[1])
    rot = tuple(math.radians(a) for a in (obj["rotation_deg"][0], obj["rotation_deg"][2], obj["rotation_deg"][1]))
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o=bpy.context.object; o.dimensions=scale
    elif kind in ("sphere", "capsule"):
        bpy.ops.mesh.primitive_uv_sphere_add(location=loc, rotation=rot); o=bpy.context.object; o.scale=scale
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(radius=scale[0], depth=scale[1], location=loc, rotation=rot); o=bpy.context.object; o.scale=(1, scale[2]/max(scale[0],.001), 1)
    elif kind in ("cone", "pyramid"):
        bpy.ops.mesh.primitive_cone_add(vertices=4 if kind=="pyramid" else 32, radius1=scale[0], depth=scale[1], location=loc, rotation=rot); o=bpy.context.object; o.scale=(1, scale[2]/max(scale[0],.001), 1)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=scale[0], minor_radius=scale[0]*obj.get("params",{{}}).get("tube",.3), location=loc, rotation=(rot[0]+math.pi/2, rot[1], rot[2])); o=bpy.context.object
    elif kind == "plane":
        bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot); o=bpy.context.object; o.dimensions=(scale[0], scale[2], 0)
    else:  # star / vase / lathe: editable starting block, refine freely
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o=bpy.context.object; o.dimensions=scale
    o.name = obj["group"] + " - " + obj["name"]
    if o.data and hasattr(o.data, "materials"):
        o.data.materials.append(material(obj))
    for parent in list(o.users_collection):
        parent.objects.unlink(o)
    collection.objects.link(o)
    return o

for obj in SCENE["objects"]:
    add(obj)
bpy.ops.object.select_all(action="DESELECT")
print("Prompt 3D Studio: created", len(SCENE["objects"]), "objects")
'''
    return script.encode()

EXPORTERS={"obj":export_obj,"stl":export_stl,"gltf":export_gltf,"glb":export_glb,"blender":lambda s,d=2:export_blender(s),
           "json":lambda s,d=2:json.dumps(s,indent=2).encode()}
EXTENSIONS={"obj":"obj","stl":"stl","gltf":"gltf","glb":"glb","blender":"py","json":"json"}
MIME={"obj":"text/plain","stl":"model/stl","gltf":"model/gltf+json","glb":"model/gltf-binary","blender":"text/x-python","json":"application/json"}

# --- v2 masterclass exporters ------------------------------------------------
import math as _math
from .geometry import local_mesh as _local_mesh, smooth_normals as _smooth, box_uvs as _uvs

def _quat_mul(a,b):
    ax,ay,az,aw=a; bx,by,bz,bw=b
    return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx,
            aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)
def _quat_euler(deg):
    rx,ry,rz=[_math.radians(float(a))/2 for a in deg]
    qx=(_math.sin(rx),0,0,_math.cos(rx)); qy=(0,_math.sin(ry),0,_math.cos(ry)); qz=(0,0,_math.sin(rz),_math.cos(rz))
    return list(_quat_mul(qz,_quat_mul(qy,qx)))
def _quat_axis(axis,deg):
    h=_math.radians(deg)/2; s=_math.sin(h)
    return [axis[0]*s,axis[1]*s,axis[2]*s,_math.cos(h)]
def _look_quat(pos,target=(0,1.2,0)):
    # glTF lights/cameras look down -Z.
    d=[target[i]-pos[i] for i in range(3)]; l=_math.sqrt(sum(x*x for x in d)) or 1; d=[x/l for x in d]
    f=[-x for x in d]  # local +Z points away from target
    up=(0,1,0)
    r=[up[1]*f[2]-up[2]*f[1],up[2]*f[0]-up[0]*f[2],up[0]*f[1]-up[1]*f[0]]
    rl=_math.sqrt(sum(x*x for x in r)) or 1; r=[x/rl for x in r]
    u=[f[1]*r[2]-f[2]*r[1],f[2]*r[0]-f[0]*r[2],f[0]*r[1]-f[1]*r[0]]
    # rotation matrix columns r,u,f -> quaternion
    m00,m01,m02=r[0],u[0],f[0]; m10,m11,m12=r[1],u[1],f[1]; m20,m21,m22=r[2],u[2],f[2]
    tr=m00+m11+m22
    if tr>0:
        s=_math.sqrt(tr+1)*2; return [(m21-m12)/s,(m02-m20)/s,(m10-m01)/s,s/4]
    if m00>m11 and m00>m22:
        s=_math.sqrt(1+m00-m11-m22)*2; return [s/4,(m01+m10)/s,(m02+m20)/s,(m21-m12)/s]
    if m11>m22:
        s=_math.sqrt(1+m11-m00-m22)*2; return [(m01+m10)/s,s/4,(m12+m21)/s,(m02-m20)/s]
    s=_math.sqrt(1+m22-m00-m11)*2; return [(m02+m20)/s,(m12+m21)/s,s/4,(m10-m01)/s]

_SMOOTH={"sphere","capsule","cylinder","cone","torus","vase","lathe","terrain","arch","helix","tube","disc","icosphere","rounded_box"}
def _gltf_dict_v2(scene,detail=2):
    binary=bytearray(); views=[]; accessors=[]; meshes=[]; nodes=[]; materials=[]; mat_index={}
    def add_view(data,target=None):
        while len(binary)%4: binary.append(0)
        off=len(binary); binary.extend(data)
        v={"buffer":0,"byteOffset":off,"byteLength":len(data)}
        if target: v["target"]=target
        views.append(v); return len(views)-1
    def add_accessor(data,ctype,count,typ,target=None,mn=None,mx=None):
        a={"bufferView":add_view(data,target),"componentType":ctype,"count":count,"type":typ}
        if mn is not None: a["min"]=mn; a["max"]=mx
        accessors.append(a); return len(accessors)-1
    def material(obj):
        m=obj.get("material",{})
        key=(tuple(obj["color"]),m.get("roughness",.55),m.get("metallic",.05),tuple(m.get("emissive",[0,0,0])),
             m.get("emissive_strength",1),m.get("alpha",1),m.get("clearcoat",0),m.get("sheen",0))
        if key in mat_index: return mat_index[key]
        alpha=float(m.get("alpha",1))
        lin=[(c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4) for c in obj["color"]]
        mat={"name":f"mat_{len(materials)}","pbrMetallicRoughness":{"baseColorFactor":[*lin,alpha],
             "roughnessFactor":float(m.get("roughness",.55)),"metallicFactor":float(m.get("metallic",.05))},
             "emissiveFactor":list(m.get("emissive",[0,0,0])),"doubleSided":True,"extensions":{}}
        if alpha<1: mat["alphaMode"]="BLEND"
        if float(m.get("clearcoat",0))>0:
            mat["extensions"]["KHR_materials_clearcoat"]={"clearcoatFactor":float(m["clearcoat"]),
                "clearcoatRoughnessFactor":float(m.get("clearcoat_roughness",.25))}
        if float(m.get("emissive_strength",1))!=1:
            mat["extensions"]["KHR_materials_emissive_strength"]={"emissiveStrength":float(m["emissive_strength"])}
        if float(m.get("sheen",0))>0:
            mat["extensions"]["KHR_materials_sheen"]={"sheenColorFactor":[c*float(m["sheen"]) for c in obj["color"]],
                "sheenRoughnessFactor":.6}
        if not mat["extensions"]: del mat["extensions"]
        materials.append(mat); mat_index[key]=len(materials)-1; return mat_index[key]
    for obj in scene["objects"]:
        verts,faces=_local_mesh(obj,detail)
        if obj["kind"] in _SMOOTH:
            normals=_smooth(verts,faces); uvs=_uvs(verts)
            pos=[c for v in verts for c in v]; nor=[c for n in normals for c in n]
            uv=[c for t in uvs for c in t]; idx=[i for f in faces for i in f]
        else:
            pos=[];nor=[];uv=[];idx=[]
            for a,b,c in faces:
                n=face_normal(verts[a],verts[b],verts[c]); base=len(pos)//3
                for i in (a,b,c):
                    pos.extend(verts[i]); nor.extend(n); uv.extend(_uvs([verts[i]])[0])
                idx.extend([base,base+1,base+2])
        xs,ys,zs=pos[0::3],pos[1::3],pos[2::3]
        pa=add_accessor(struct.pack("<"+"f"*len(pos),*pos),5126,len(pos)//3,"VEC3",34962,[min(xs),min(ys),min(zs)],[max(xs),max(ys),max(zs)])
        na=add_accessor(struct.pack("<"+"f"*len(nor),*nor),5126,len(nor)//3,"VEC3",34962)
        ua=add_accessor(struct.pack("<"+"f"*len(uv),*uv),5126,len(uv)//2,"VEC2",34962)
        ia=add_accessor(struct.pack("<"+"I"*len(idx),*idx),5125,len(idx),"SCALAR",34963)
        meshes.append({"name":f"{obj['group']} {obj['name']}","primitives":[{"attributes":{"POSITION":pa,"NORMAL":na,"TEXCOORD_0":ua},"indices":ia,"material":material(obj),"mode":4}]})
        nodes.append({"name":f"{obj['group']} - {obj['name']}","mesh":len(meshes)-1,
                      "translation":[float(x) for x in obj["position"]],
                      "rotation":_quat_euler(obj.get("rotation_deg",[0,0,0])),
                      "scale":[float(x) for x in obj["scale"]]})
    # Lights (KHR_lights_punctual)
    lights=[]; light_nodes=[]
    for light in scene.get("environment",{}).get("lights",[]):
        if light["type"] not in ("directional","point","spot"): continue
        entry={"name":light["name"],"type":light["type"],"color":list(light["color"]),"intensity":float(light["intensity"])}
        if light["type"] in ("point","spot") and light.get("range"): entry["range"]=float(light["range"])
        lights.append(entry)
        light_nodes.append({"name":f"Light - {light['name']}","translation":[float(x) for x in light["position"]],
                            "rotation":_look_quat(light["position"]),
                            "extensions":{"KHR_lights_punctual":{"light":len(lights)-1}}})
    # Camera
    cam=scene.get("camera",{}); cameras=[]; cam_node=None
    if cam:
        cameras.append({"name":"Hero Camera","type":"perspective",
                        "perspective":{"aspectRatio":1.5,"yfov":_math.radians(cam.get("fov_deg",42)),"znear":.1,"zfar":200}})
        cam_node={"name":"Hero Camera","camera":0,"translation":[float(x) for x in cam["position"]],
                  "rotation":_look_quat(cam["position"],tuple(cam.get("target",[0,1.2,0])))}
    all_nodes=nodes+light_nodes+([cam_node] if cam_node else [])
    # Animations: TRS channels per mesh node (skip ground)
    animations=[]
    for anim in scene.get("animations",[]):
        dur=float(anim.get("duration",4.0)); times=[0.0,dur/2,dur]
        ta=add_accessor(struct.pack("<3f",*times),5126,3,"SCALAR",None,[0.0],[dur])
        samplers=[]; channels=[]
        for ni,obj in enumerate(scene["objects"]):
            if obj.get("group")=="environment": continue
            base_t=[float(x) for x in obj["position"]]; base_q=_quat_euler(obj.get("rotation_deg",[0,0,0]))
            base_s=[float(x) for x in obj["scale"]]
            phase=(ni%7)*.12
            if anim["type"]=="spin":
                vals=[list(_quat_mul(base_q,_quat_axis((0,1,0),a))) for a in (0,180,360)]
                path,flat="rotation",[c for v in vals for c in v]; typ="VEC4"
            elif anim["type"] in ("bounce","float"):
                amp=.38 if anim["type"]=="bounce" else .18
                vals=[[base_t[0],base_t[1]+(amp if i==1 else 0),base_t[2]] for i in range(3)]
                path,flat="translation",[c for v in vals for c in v]; typ="VEC3"
            elif anim["type"]=="wave":
                vals=[list(_quat_mul(base_q,_quat_axis((0,0,1),a))) for a in (-8,8,-8)]
                path,flat="rotation",[c for v in vals for c in v]; typ="VEC4"
            else:  # pulse
                vals=[[v*(1.09 if i==1 else 1.0) for v in base_s] for i in range(3)]
                path,flat="scale",[c for v in vals for c in v]; typ="VEC3"
            va=add_accessor(struct.pack("<"+"f"*len(flat),*flat),5126,3,typ)
            samplers.append({"input":ta,"output":va,"interpolation":"LINEAR"})
            channels.append({"sampler":len(samplers)-1,"target":{"node":ni,"path":path}})
        if channels: animations.append({"name":anim["name"],"samplers":samplers,"channels":channels})
    ext_used=[]
    if lights: ext_used.append("KHR_lights_punctual")
    for m in materials:
        for e in m.get("extensions",{}):
            if e not in ext_used: ext_used.append(e)
    gltf={"asset":{"version":"2.0","generator":"Prompt 3D Studio v2"},"scene":0,
          "scenes":[{"name":scene.get("title","scene"),"nodes":list(range(len(all_nodes)))}],
          "nodes":all_nodes,"meshes":meshes,"materials":materials,"accessors":accessors,"bufferViews":views,
          "buffers":[{"byteLength":len(binary)}]}
    if ext_used: gltf["extensionsUsed"]=ext_used
    if lights: gltf["extensions"]={"KHR_lights_punctual":{"lights":lights}}
    if cameras: gltf["cameras"]=cameras
    if animations: gltf["animations"]=animations
    return gltf,bytes(binary)

def export_gltf(scene,detail=2):  # noqa: F811
    gltf,binary=_gltf_dict_v2(scene,detail)
    gltf["buffers"][0]["uri"]="data:application/octet-stream;base64,"+base64.b64encode(binary).decode()
    return json.dumps(gltf,indent=2).encode()
def export_glb(scene,detail=2):  # noqa: F811
    gltf,binary=_gltf_dict_v2(scene,detail)
    js=json.dumps(gltf,separators=(",",":")).encode(); js+=b" "*((4-len(js)%4)%4)
    binary+=b"\0"*((4-len(binary)%4)%4)
    total=12+8+len(js)+8+len(binary)
    return struct.pack("<III",0x46546C67,2,total)+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(binary),0x004E4942)+binary

def export_obj(scene,detail=2):  # noqa: F811 - with normals + UVs
    lines=["# Prompt 3D Studio v2 - original procedural scene",f"# {scene.get('title','scene')}"]
    offset=1
    for obj in scene["objects"]:
        verts,faces=world_mesh(obj,detail); r,g,b=obj["color"]
        normals=_smooth(verts,faces); uvs=_uvs(_local_mesh(obj,detail)[0])
        lines.append(f"o {_safe(obj['group'])}_{_safe(obj['name'])}")
        lines += [f"v {x:.6f} {y:.6f} {z:.6f} {r:.4f} {g:.4f} {b:.4f}" for x,y,z in verts]
        lines += [f"vn {x:.6f} {y:.6f} {z:.6f}" for x,y,z in normals]
        lines += [f"vt {u:.6f} {v:.6f}" for u,v in uvs]
        lines += [f"f {a+offset}/{a+offset}/{a+offset} {b+offset}/{b+offset}/{b+offset} {c+offset}/{c+offset}/{c+offset}" for a,b,c in faces]
        offset+=len(verts)
    return ("\n".join(lines)+"\n").encode()

def export_ply(scene,detail=2):
    verts_all=[]; faces_all=[]; colors=[]
    for obj in scene["objects"]:
        verts,faces=world_mesh(obj,detail); base=len(verts_all)
        verts_all+=verts; colors+=[obj["color"]]*len(verts)
        faces_all+=[(a+base,b+base,c+base) for a,b,c in faces]
    normals=_smooth(verts_all,faces_all)
    head=["ply","format ascii 1.0","comment Prompt 3D Studio v2",
          f"element vertex {len(verts_all)}","property float x","property float y","property float z",
          "property float nx","property float ny","property float nz",
          "property uchar red","property uchar green","property uchar blue",
          f"element face {len(faces_all)}","property list uchar int vertex_indices","end_header"]
    body=[f"{x:.6f} {y:.6f} {z:.6f} {nx:.6f} {ny:.6f} {nz:.6f} {int(r*255)} {int(g*255)} {int(b*255)}"
          for (x,y,z),(nx,ny,nz),(r,g,b) in zip(verts_all,normals,colors)]
    body+=[f"3 {a} {b} {c}" for a,b,c in faces_all]
    return ("\n".join(head+body)+"\n").encode()

def export_usda(scene,detail=2):
    lines=['#usda 1.0','(','    defaultPrim = "Scene"','    metersPerUnit = 1','    upAxis = "Y"',')','',
           'def Xform "Scene"','{']
    for i,obj in enumerate(scene["objects"]):
        verts,faces=world_mesh(obj,detail); r,g,b=obj["color"]
        name=_safe(obj["group"]+"_"+obj["name"])+f"_{i}"
        pts=", ".join(f"({x:.5f}, {y:.5f}, {z:.5f})" for x,y,z in verts)
        counts=", ".join("3" for _ in faces); idx=", ".join(str(j) for f in faces for j in f)
        lines += [f'    def Mesh "{name}"','    {',
                  f'        point3f[] points = [{pts}]',
                  f'        int[] faceVertexCounts = [{counts}]',
                  f'        int[] faceVertexIndices = [{idx}]',
                  f'        color3f[] primvars:displayColor = [({r:.4f}, {g:.4f}, {b:.4f})] (interpolation = "constant")',
                  '    }']
    for light in scene.get("environment",{}).get("lights",[]):
        if light["type"]=="ambient": continue
        typ="DistantLight" if light["type"]=="directional" else "SphereLight"
        px,py,pz=light["position"]; cr,cg,cb=light["color"]
        lines += [f'    def {typ} "Light_{_safe(light["name"])}"','    {',
                  f'        float inputs:intensity = {float(light["intensity"]):.3f}',
                  f'        color3f inputs:color = ({cr:.4f}, {cg:.4f}, {cb:.4f})',
                  f'        double3 xformOp:translate = ({px}, {py}, {pz})',
                  '        uniform token[] xformOpOrder = ["xformOp:translate"]','    }']
    lines.append('}')
    return ("\n".join(lines)+"\n").encode()

EXPORTERS.update({"obj":export_obj,"gltf":export_gltf,"glb":export_glb,"ply":export_ply,"usda":export_usda})
EXTENSIONS.update({"ply":"ply","usda":"usda"})
MIME.update({"ply":"model/ply","usda":"model/vnd.usda"})

def export_blender(scene,detail=2):  # noqa: F811 - exact meshes, lights, camera, keyframes
    meshes=[]
    for obj in scene["objects"]:
        verts,faces=_local_mesh(obj,detail)
        meshes.append({"verts":[[round(c,5) for c in v] for v in verts],"faces":[list(f) for f in faces]})
    payload=base64.b64encode(json.dumps({"scene":scene,"meshes":meshes}).encode()).decode()
    script=f'''# Prompt 3D Studio v2 -> Blender (exact procedural meshes)
# Blender > Scripting > Open > Run Script (Alt+P). Safe to re-run: new collection.
# Headless: blender --background --factory-startup --python this_file.py
import bpy, json, math, base64
from mathutils import Vector
DATA = json.loads(base64.b64decode('{payload}'))
SCENE, MESHES = DATA["scene"], DATA["meshes"]
collection = bpy.data.collections.new("Prompt 3D Studio v2")
bpy.context.scene.collection.children.link(collection)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 96

def principled(mat):
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    return None

def material(obj):
    m = obj.get("material", {{}})
    key = "P3D_" + "_".join(str(round(c,3)) for c in obj["color"]) + f"_{{m.get('roughness',.55)}}_{{m.get('metallic',.05)}}"
    mat = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    mat.use_nodes = True
    bsdf = principled(mat)
    if bsdf:
        def set_in(names, value):
            for n in names:
                if n in bsdf.inputs:
                    bsdf.inputs[n].default_value = value; return
        set_in(["Base Color"], (*obj["color"], m.get("alpha", 1.0)))
        set_in(["Roughness"], m.get("roughness", 0.55))
        set_in(["Metallic"], m.get("metallic", 0.05))
        set_in(["Coat Weight", "Clearcoat"], m.get("clearcoat", 0.0))
        set_in(["Coat Roughness", "Clearcoat Roughness"], m.get("clearcoat_roughness", 0.25))
        set_in(["IOR"], m.get("ior", 1.5))
        set_in(["Emission Color", "Emission"], (*m.get("emissive", [0,0,0]), 1.0))
        set_in(["Emission Strength"], m.get("emissive_strength", 1.0) if any(m.get("emissive", [])) else 0.0)
    return mat

SMOOTH = {{"sphere","capsule","cylinder","cone","torus","vase","lathe","terrain","arch","helix","tube","disc","icosphere","rounded_box"}}
created = []
for obj, mesh_data in zip(SCENE["objects"], MESHES):
    # Studio Y-up -> Blender Z-up: (x, y, z) -> (x, -z, y)
    verts = [(x, -z, y) for x, y, z in mesh_data["verts"]]
    me = bpy.data.meshes.new(obj["group"] + " - " + obj["name"])
    me.from_pydata(verts, [], mesh_data["faces"]); me.update()
    o = bpy.data.objects.new(obj["group"] + " - " + obj["name"], me)
    collection.objects.link(o)
    pos, scale = obj["position"], obj["scale"]
    o.location = (pos[0], -pos[2], pos[1])
    o.scale = (scale[0], scale[2], scale[1])
    rot = obj.get("rotation_deg", [0,0,0])
    o.rotation_euler = (math.radians(rot[0]), math.radians(rot[2]), math.radians(rot[1]))
    if obj["kind"] in SMOOTH:
        for poly in me.polygons: poly.use_smooth = True
    if obj["kind"] in {{"box","prism","gear"}}:
        bev = o.modifiers.new("Soft edges", type="BEVEL"); bev.width = 0.02; bev.segments = 3
        bev.limit_method = "ANGLE"; bev.angle_limit = math.radians(30)
    me.materials.append(material(obj))
    created.append(o)

def aim(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

env = SCENE.get("environment", {{}})
world = bpy.context.scene.world or bpy.data.worlds.new("World")
bpy.context.scene.world = world; world.use_nodes = True
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg:
    hexcol = env.get("sky_top", "#dbeafe").lstrip("#")
    rgb = tuple(int(hexcol[i:i+2], 16)/255 for i in (0,2,4))
    bg.inputs[0].default_value = (*rgb, 1.0); bg.inputs[1].default_value = 0.45
for light in env.get("lights", []):
    if light["type"] == "ambient": continue
    data = bpy.data.lights.new(light["name"], type="SUN" if light["type"]=="directional" else "POINT")
    data.energy = light["intensity"] * (2.2 if light["type"]=="directional" else 28)
    data.color = tuple(light["color"])
    if hasattr(data, "shadow_soft_size"): data.shadow_soft_size = 0.35
    lo = bpy.data.objects.new("Light - " + light["name"], data); collection.objects.link(lo)
    p = light["position"]; lo.location = (p[0], -p[2], p[1]); aim(lo, (0, 0, 1.2))

cam_data = bpy.data.cameras.new("Hero Camera"); cam_data.lens = 42
cam = bpy.data.objects.new("Hero Camera", cam_data); collection.objects.link(cam)
cp = SCENE.get("camera", {{}}).get("position", [7.5, 5.2, 9.5])
cam.location = (cp[0], -cp[2], cp[1]); aim(cam, (0, 0, 1.4))
bpy.context.scene.camera = cam
bpy.context.scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.context.scene, "eevee") else "BLENDER_EEVEE"

for anim in SCENE.get("animations", []):
    for o in created:
        if o.name.startswith("environment"): continue
        base_loc, base_rot, base_scale = tuple(o.location), tuple(o.rotation_euler), tuple(o.scale)
        for frame, phase in ((1, 0.0), (48, 1.0), (96, 0.0)):
            bpy.context.scene.frame_set(frame)
            o.location, o.rotation_euler, o.scale = base_loc, base_rot, base_scale
            if anim["type"] == "spin":
                o.rotation_euler.z = base_rot[2] + phase * math.pi
                if frame == 96: o.rotation_euler.z = base_rot[2] + 2 * math.pi
                o.keyframe_insert("rotation_euler", frame=frame)
            elif anim["type"] in ("bounce", "float"):
                o.location.z = base_loc[2] + phase * (0.38 if anim["type"]=="bounce" else 0.18)
                o.keyframe_insert("location", frame=frame)
            elif anim["type"] == "wave":
                o.rotation_euler.x = base_rot[0] + (0.14 if phase else -0.14)
                o.keyframe_insert("rotation_euler", frame=frame)
            else:
                f = 1.09 if phase else 1.0; o.scale = tuple(v*f for v in base_scale)
                o.keyframe_insert("scale", frame=frame)
        o.location, o.rotation_euler, o.scale = base_loc, base_rot, base_scale
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
print("AGENT_OK Prompt 3D Studio v2:", len(created), "objects,", len(SCENE.get("animations", [])), "animations")
'''
    return script.encode()
EXPORTERS["blender"]=export_blender
