#!/usr/bin/env python3
"""Validate exported Level 0 anomaly GLBs and their fixed Rapier proxy sidecars."""
from __future__ import annotations
import argparse,json,math,struct
from pathlib import Path

def glb(path):
    raw=path.read_bytes()
    if len(raw)<20: raise ValueError("GLB too short")
    magic,version,total=struct.unpack_from("<4sII",raw,0)
    size,kind=struct.unpack_from("<II",raw,12)
    if magic!=b"glTF" or version!=2 or total!=len(raw) or kind!=0x4E4F534A or 20+size>len(raw):
        raise ValueError("invalid GLB 2.0 container")
    return json.loads(raw[20:20+size].rstrip(b" \t\r\n\0").decode())

def common(path,sidepath,required,minmeshes,mintris):
    doc=glb(path); side=json.loads(sidepath.read_text())
    nodes=doc.get("nodes",[]); meshes=doc.get("meshes",[])
    names={x.get("name") for x in nodes}
    missing=required-names
    if missing: raise ValueError("missing required nodes: "+", ".join(sorted(missing)))
    if any(isinstance(n,str) and n.startswith("PreviewOnly_") for n in names):
        raise ValueError("preview-only objects leaked into runtime GLB")
    if len(meshes)<minmeshes: raise ValueError(f"expected at least {minmeshes} meshes")
    materials=doc.get("materials",[]); textures=doc.get("textures",[]); images=doc.get("images",[])
    if not materials or len(textures)<3 or len(images)<3: raise ValueError("missing embedded PBR texture payload")
    tris=0; accessors=doc.get("accessors",[])
    for mesh in meshes:
        for prim in mesh.get("primitives",[]):
            if prim.get("mode",4)!=4: raise ValueError("non-triangle primitive")
            idx=prim.get("indices")
            accessor=idx if idx is not None else prim.get("attributes",{}).get("POSITION")
            if not isinstance(accessor,int) or not 0<=accessor<len(accessors): raise ValueError("bad triangle accessor")
            count=accessors[accessor].get("count",0)
            if count<=0 or (idx is not None and count%3): raise ValueError("bad primitive index count")
            tris+=count//3 if idx is not None else count//3
    if tris<mintris: raise ValueError(f"too few triangles: {tris}")
    for material in materials:
        pbr=material.get("pbrMetallicRoughness")
        if not isinstance(pbr,dict): raise ValueError("missing glTF PBR material")
        for info in (pbr.get("baseColorTexture"),pbr.get("metallicRoughnessTexture"),
                     material.get("normalTexture"),material.get("occlusionTexture")):
            if info is not None and (not isinstance(info.get("index"),int) or not 0<=info["index"]<len(textures)):
                raise ValueError("invalid glTF texture reference")
    if (side.get("schemaVersion")!=1 or side.get("coordinateSystem")!="glTF Y-up"
        or side.get("units")!="meters" or side.get("bodyType")!="fixed"):
        raise ValueError("invalid collider sidecar coordinate system or body type")
    coll=side.get("colliders")
    if not isinstance(coll,list) or not coll: raise ValueError("no collider proxies")
    for c in coll:
        center,ext=c.get("center"),c.get("halfExtents")
        if c.get("shape")!="cuboid" or not isinstance(center,list) or len(center)!=3 or not isinstance(ext,list) or len(ext)!=3:
            raise ValueError("invalid cuboid collider shape")
        if any(not isinstance(x,(int,float)) for x in center) or any(not isinstance(x,(int,float)) or x<=0 for x in ext):
            raise ValueError("invalid cuboid collider dimensions")
        rot=c.get("rotation")
        if rot is not None and (not isinstance(rot,list) or len(rot)!=4 or any(not isinstance(x,(int,float)) for x in rot)):
            raise ValueError("invalid collider quaternion")
    return doc,{"glbBytes":path.stat().st_size,"nodes":len(nodes),"meshes":len(meshes),
       "materials":len(materials),"images":len(images),"textures":len(textures),"triangles":tris,"colliders":len(coll)}

def pillar(path,sidepath):
    req={"Level0_PillarGridCell_Origin","Level0_PillarGridCell_Floor","Level0_PillarGridCell_Pillar"}
    doc,r=common(path,sidepath,req,2,12); s=json.loads(sidepath.read_text())
    if s.get("module")!={"cellWidth":8.0,"cellDepth":8.0,"repeatMode":"regular-grid"}:
        raise ValueError("pillar cell must be an 8 m regular grid module")
    p=next((c for c in s["colliders"] if c.get("name")=="Pillar"),None)
    if len(s["colliders"])!=2 or p is None or p["halfExtents"]!=[.55,1.6,.55]:
        raise ValueError("pillar collider mismatch")
    r["cellWidthMeters"]=8.0
    return r

def pits(path,sidepath):
    req={"Level0_PitCluster_Origin"}|{f"Level0_PitCluster_Shaft_{i:02d}" for i in range(1,10)}|{f"Level0_PitCluster_FloorTile_{i:02d}" for i in range(1,10)}
    doc,r=common(path,sidepath,req,18,900)
    if any("Bottom" in (n.get("name") or "") for n in doc.get("nodes",[])):
        raise ValueError("pit cluster must not contain a modeled shaft bottom")
    s=json.loads(sidepath.read_text()); group=s.get("cluster",{}); opens=group.get("openings",[]); coll=s["colliders"]
    if group.get("openingCount")!=9 or group.get("noBottom") is not True or len(opens)!=9:
        raise ValueError("pit cluster requires nine open-bottom openings")
    if len(coll)!=36: raise ValueError("each pit must have four floor collider plates")
    for op in opens:
        pid,center,radius=op.get("id"),op.get("center"),op.get("radius")
        if not isinstance(center,list) or len(center)!=3 or not isinstance(radius,(int,float)) or radius<=0:
            raise ValueError("bad pit opening metadata")
        plates=[c for c in coll if c.get("pitId")==pid]
        if len(plates)!=4: raise ValueError(f"{pid} floor plate count mismatch")
        cx,cz=float(center[0]),float(center[2])
        for p in plates:
            px,pz=float(p["center"][0]),float(p["center"][2]); hx,hz=float(p["halfExtents"][0]),float(p["halfExtents"][2])
            dx=max(abs(cx-px)-hx,0); dz=max(abs(cz-pz)-hz,0)
            if math.hypot(dx,dz)<float(radius)-1e-4: raise ValueError(f"{p.get('name')} overlaps the open shaft")
    r.update({"openingCount":9,"bottomMeshes":0,"pattern":"3x3 grouped grid"})
    return r

def arch(path,sidepath):
    req={"Level0_ArchTransition_Origin","Level0_ArchTransition_Floor","Level0_ArchTransition_LeftPier",
         "Level0_ArchTransition_RightPier","Level0_ArchTransition_HeadHeader","Level0_ArchTransition_ArchBand"}
    doc,r=common(path,sidepath,req,5,400); s=json.loads(sidepath.read_text()); op=s.get("opening",{})
    inner,outer=op.get("innerRadius"),op.get("outerRadius")
    if not (isinstance(inner,(int,float)) and isinstance(outer,(int,float)) and 0<inner<outer):
        raise ValueError("invalid arch radii")
    if abs(float(op.get("width",0))-2*float(inner))>1e-5: raise ValueError("arch width/radius mismatch")
    piers=[c for c in s["colliders"] if c.get("name") in ("ArchLeftPier","ArchRightPier")]
    if len(piers)!=2: raise ValueError("both lower vertical jamb/pier colliders are required")
    for p in piers:
        if abs(abs(float(p["center"][0]))-2.45)>1e-4 or abs(float(p["halfExtents"][0])-1.55)>1e-4:
            raise ValueError("arch vertical piers must fill jambs from 0.9 m to outer wall edge")
    band=[c for c in s["colliders"] if str(c.get("name","")).startswith("ArchBandSegment_")]
    if len(band)!=24: raise ValueError("arch requires 24 curved-band collider proxies")
    for c in band:
        x,y,_=c["center"]; rad=math.hypot(float(x),float(y)-float(op["springHeight"]))
        if rad-float(c["halfExtents"][1])<float(inner)-1e-3:
            raise ValueError(f"{c['name']} intrudes into arch opening")
    r.update({"openingWidthMeters":float(op["width"]),"verticalJambs":2,"archBandSegments":24})
    return r

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input-dir",type=Path,required=True); ap.add_argument("--report-dir",type=Path,required=True)
    args=ap.parse_args(); args.report_dir.mkdir(parents=True,exist_ok=True)
    jobs={"pillar":("level0_pillar_grid_cell","pillar"),"pits":("level0_grouped_pit_cluster","pits"),"arch":("level0_arch_transition_module","arch")}
    reports={}
    for name,(base,fn) in jobs.items():
        reports[name]=globals()[fn](args.input_dir/f"{base}.glb",args.input_dir/f"{base}_colliders.json")
        reports[name]["validation"]="passed"
        (args.report_dir/f"level0_{name}_validation.json").write_text(json.dumps(reports[name],indent=2)+"\n")
    print(json.dumps(reports,indent=2))
if __name__=="__main__": main()
