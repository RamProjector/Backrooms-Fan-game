#!/usr/bin/env python3
"""Build three static Level 0 anomaly modules with Blender 4.5 LTS."""
from __future__ import annotations
import json, math, os
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
CARPET=ROOT/"public/assets/level-0/carpet016"
WALL=ROOT/"public/assets/level-0/wallpaper001a"
OUT=Path(os.environ.get("LEVEL0_ANOMALIES_OUTPUT", ROOT/"artifacts"))
PITS=(-2.4,0.0,2.4)
RADII=((0.55,0.74,0.62),(0.86,0.57,0.76),(0.68,0.91,0.59))
INNER,OUTER,SPRING,HEIGHT,DEPTH=0.9,1.12,2.05,3.4,0.24
ASSETS={
"pillar":("GameAsset_Level0_PillarGridCell","level0_pillar_grid_cell"),
"pits":("GameAsset_Level0_GroupedPitCluster","level0_grouped_pit_cluster"),
"arch":("GameAsset_Level0_ArchTransition","level0_arch_transition_module"),
}
NAMES={
"pillar":("level0_pillar_grid_cell.glb","level0_pillar_grid_cell_colliders.json","level0_pillar_grid_cell_metadata.json","level0_pillar_grid_cell_preview.png"),
"pits":("level0_grouped_pit_cluster.glb","level0_grouped_pit_cluster_colliders.json","level0_grouped_pit_cluster_metadata.json","level0_grouped_pit_cluster_preview.png"),
"arch":("level0_arch_transition_module.glb","level0_arch_transition_module_colliders.json","level0_arch_transition_module_metadata.json","level0_arch_transition_module_preview.png"),
}

def img(path,space):
    x=bpy.data.images.load(str(path),check_existing=True)
    x.colorspace_settings.name=space
    x.pack()
    return x

def ao_group():
    name="glTF Material Output"
    g=bpy.data.node_groups.get(name)
    if g is None:
        g=bpy.data.node_groups.new(name,"ShaderNodeTree")
        g.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
        g.nodes.new("NodeGroupInput"); g.nodes.new("NodeGroupOutput")
    elif not any(s.item_type=="SOCKET" and s.in_out=="INPUT" and s.name=="Occlusion" for s in g.interface.items_tree):
        g.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
    return g

def mat(name,folder,prefix,tint,tint_mix,bump,has_ao=False):
    paths={
      "color":folder/f"{prefix}_2K-JPG_Color.jpg",
      "normal":folder/f"{prefix}_2K-JPG_NormalGL.jpg",
      "rough":folder/f"{prefix}_2K-JPG_Roughness.jpg",
      "height":folder/f"{prefix}_2K-JPG_Displacement.jpg",
    }
    if has_ao: paths["ao"]=folder/f"{prefix}_2K-JPG_AmbientOcclusion.jpg"
    missing=[str(p) for p in paths.values() if not p.is_file()]
    if missing: raise FileNotFoundError("Missing PBR maps: "+", ".join(missing))
    m=bpy.data.materials.new(name); m.use_nodes=True
    ns=m.node_tree.nodes; ls=m.node_tree.links; ns.clear()
    out=ns.new("ShaderNodeOutputMaterial"); out.location=(620,80)
    bs=ns.new("ShaderNodeBsdfPrincipled"); bs.location=(380,80)
    bs.inputs["Roughness"].default_value=0.88
    ls.new(bs.outputs["BSDF"],out.inputs["Surface"])
    color=ns.new("ShaderNodeTexImage"); color.image=img(paths["color"],"sRGB"); color.location=(-720,300)
    tintn=ns.new("ShaderNodeMixRGB"); tintn.blend_type="MULTIPLY"
    tintn.inputs["Fac"].default_value=tint_mix; tintn.inputs["Color2"].default_value=tint
    ls.new(color.outputs["Color"],tintn.inputs["Color1"]); ls.new(tintn.outputs["Color"],bs.inputs["Base Color"])
    rough=ns.new("ShaderNodeTexImage"); rough.image=img(paths["rough"],"Non-Color"); rough.location=(-720,60)
    ls.new(rough.outputs["Color"],bs.inputs["Roughness"])
    normal=ns.new("ShaderNodeTexImage"); normal.image=img(paths["normal"],"Non-Color"); normal.location=(-720,-180)
    nmap=ns.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value=0.82; nmap.location=(-280,-100)
    ls.new(normal.outputs["Color"],nmap.inputs["Color"])
    height=ns.new("ShaderNodeTexImage"); height.image=img(paths["height"],"Non-Color"); height.location=(-720,-420)
    bn=ns.new("ShaderNodeBump"); bn.inputs["Strength"].default_value=bump[0]; bn.inputs["Distance"].default_value=bump[1]
    bn.location=(40,-120); ls.new(height.outputs["Color"],bn.inputs["Height"])
    ls.new(nmap.outputs["Normal"],bn.inputs["Normal"]); ls.new(bn.outputs["Normal"],bs.inputs["Normal"])
    if has_ao:
        a=ns.new("ShaderNodeTexImage"); a.image=img(paths["ao"],"Non-Color"); a.location=(-720,-650)
        g=ns.new("ShaderNodeGroup"); g.node_tree=ao_group(); g.label="glTF Material Output | AO"; g.location=(-350,-520)
        ls.new(a.outputs["Color"],g.inputs["Occlusion"])
    m["sourceLicense"]="CC0 1.0"
    m["sourceColorGrade"]="Project-authored muted Level 0 palette"
    return m

def materials():
    carpet="Carpet016"; wallpaper="Wallpaper001A"
    shallow=mat("Level0 Carpet | shallow pillar-room pile",CARPET,carpet,(0.88,0.82,0.72,1),0.14,(0.16,0.00055),True)
    base=mat("Level0 Carpet | damp baseline",CARPET,carpet,(0.83,0.78,0.69,1),0.20,(0.24,0.00085),True)
    deep=mat("Level0 Carpet | deeper arch-room pile",CARPET,carpet,(0.76,0.68,0.56,1),0.26,(0.36,0.00135),True)
    wall=mat("Level0 Wallpaper | aged pale yellow",WALL,wallpaper,(1.0,0.90,0.72,1),0.24,(0.10,0.00038))
    dark=bpy.data.materials.new("Level0 Pit | near-black open shaft"); dark.use_nodes=True
    bs=next(n for n in dark.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value=(0.0004,0.00035,0.0003,1); bs.inputs["Roughness"].default_value=1
    return {"shallow":shallow,"base":base,"deep":deep,"wall":wall,"dark":dark}

def col(name):
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c

def move(obj,c):
    for old in list(obj.users_collection): old.objects.unlink(obj)
    c.objects.link(obj)

def uv_box(obj,material):
    layer=obj.data.uv_layers.active or obj.data.uv_layers.new(name="PhysicalScaleUV")
    scale=1/1.7 if "Carpet" in material.name else 1.0
    for poly in obj.data.polygons:
        n=poly.normal
        axes=(0,1) if abs(n.z)>0.5 else ((0,2) if abs(n.y)>0.5 else (1,2))
        for li in poly.loop_indices:
            v=obj.data.vertices[obj.data.loops[li].vertex_index].co
            layer.data[li].uv=(v[axes[0]]*scale,v[axes[1]]*scale)

def box(name,center,dims,material,c,bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object; move(o,c); o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Small construction edge break","BEVEL"); mod.width=bevel; mod.segments=2
        bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
        o.modifiers.new("Weighted surface normals","WEIGHTED_NORMAL")
    uv_box(o,material); return o

def mesh(name,verts,faces,material,c,uv_axes=(0,1),uv_scale=1.0):
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(verts,[],faces); me.validate(); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); c.objects.link(o); me.materials.append(material)
    layer=me.uv_layers.new(name="PhysicalScaleUV")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v=verts[me.loops[li].vertex_index]
            layer.data[li].uv=(v[uv_axes[0]]*uv_scale,v[uv_axes[1]]*uv_scale)
    return o

def gltf(p):
    x,y,z=p; return [round(float(x),6),round(float(z),6),round(float(-y),6)]

def empty(name,c):
    o=bpy.data.objects.new(name,None); c.objects.link(o); return o

def pillar(m):
    c=col(ASSETS["pillar"][0])
    box("Level0_PillarGridCell_Floor",(0,0,-.06),(8,8,.12),m["shallow"],c,0)
    box("Level0_PillarGridCell_Pillar",(0,0,1.6),(1.1,1.1,3.2),m["wall"],c)
    e=empty("Level0_PillarGridCell_Origin",c); e["cellWidthMeters"]=8.0; e["pillarCount"]=1
    return c,{"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "module":{"cellWidth":8.0,"cellDepth":8.0,"repeatMode":"regular-grid"},
      "colliders":[
       {"name":"PillarCellFloor","shape":"cuboid","center":[0,-.06,0],"halfExtents":[4,.06,4]},
       {"name":"Pillar","shape":"cuboid","center":[0,1.6,0],"halfExtents":[.55,1.6,.55]}]}

def square(cx,cy,half,n):
    out=[]
    for i in range(n):
        a=2*math.pi*i/n; x,y=math.cos(a),math.sin(a); s=half/max(abs(x),abs(y))
        out.append((cx+x*s,cy+y*s))
    return out

def pit_r(r,a,phase):
    return r*(1+.022*math.sin(5*a+phase)+.012*math.sin(11*a-phase*.7)+.008*math.sin(17*a+phase*.31))

def pit_ring(name,cx,cy,r,phase,c,material):
    n=64; half=1.2; outer=square(cx,cy,half,n); inner=[]
    for i in range(n):
        a=2*math.pi*i/n; rr=pit_r(r,a,phase); inner.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    verts=([(x,y,0) for x,y in outer]+[(x,y,0) for x,y in inner]+
           [(x,y,-.12) for x,y in outer]+[(x,y,-.12) for x,y in inner])
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j)])
    o=mesh(name,verts,faces,material,c,(0,1),1/1.7); o["openingHasBottom"]=False

def pit_shaft(name,cx,cy,r,phase,c,material):
    n=64; depths=(0,-.18,-.8,-2.2,-5,-10); verts=[]
    for d in depths:
        for i in range(n):
            a=2*math.pi*i/n; rr=pit_r(r,a,phase); verts.append((cx+rr*math.cos(a),cy+rr*math.sin(a),d))
    faces=[]
    for layer in range(len(depths)-1):
        a0,b0=layer*n,(layer+1)*n
        for i in range(n):
            j=(i+1)%n; faces.append((a0+i,a0+j,b0+j,b0+i))
    o=mesh(name,verts,faces,material,c,(0,2),1); o["openingHasBottom"]=False

def pits(m):
    c=col(ASSETS["pits"][0]); colliders=[]; openings=[]; idx=0
    for row,cy in enumerate(PITS):
        for colx,cx in enumerate(PITS):
            idx+=1; r=RADII[row][colx]; phase=idx*.37; pid=f"Pit_{idx:02d}"
            pit_ring(f"Level0_PitCluster_FloorTile_{idx:02d}",cx,cy,r,phase,c,m["base"])
            pit_shaft(f"Level0_PitCluster_Shaft_{idx:02d}",cx,cy,r,phase,c,m["dark"])
            rr=r+.045; half=1.2; strip=half-rr
            for direction,sign in (("Top",1),("Bottom",-1)):
                off=sign*(rr+half)/2
                colliders.append({"name":f"{pid}_Floor_{direction}","shape":"cuboid",
                  "center":gltf((cx,cy+off,-.06)),"halfExtents":[half,.06,strip/2],"pitId":pid})
            for direction,sign in (("Right",1),("Left",-1)):
                off=sign*(rr+half)/2
                colliders.append({"name":f"{pid}_Floor_{direction}","shape":"cuboid",
                  "center":gltf((cx+off,cy,-.06)),"halfExtents":[strip/2,.06,rr],"pitId":pid})
            openings.append({"id":pid,"center":[cx,0,-cy],"radius":round(rr,6),"nominalRadius":r,"hasBottom":False})
    e=empty("Level0_PitCluster_Origin",c); e["pitCount"]=9; e["clusterPattern"]="3x3 grouped grid"
    return c,{"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "cluster":{"pattern":"3x3 grouped grid","tileSize":2.4,"openingCount":9,"openings":openings,"noBottom":True},
      "colliders":colliders}

def arch_band(material,c):
    n=48; verts=[]
    for i in range(n+1):
        a=math.pi*i/n; x,z=math.cos(a),math.sin(a)
        verts.extend([(INNER*x,-DEPTH/2,SPRING+INNER*z),(OUTER*x,-DEPTH/2,SPRING+OUTER*z),
                      (INNER*x,DEPTH/2,SPRING+INNER*z),(OUTER*x,DEPTH/2,SPRING+OUTER*z)])
    faces=[]
    for i in range(n):
        a,b=i*4,(i+1)*4
        faces.extend([(a+1,b+1,b,a),(a+2,b+2,b+3,a+3),(a+1,a+3,b+3,b+1),(a,b,b+2,a+2)])
    faces.extend([(0,2,3,1),(n*4,n*4+1,n*4+3,n*4+2)])
    o=mesh("Level0_ArchTransition_ArchBand",verts,faces,material,c,(0,2),.9)
    o["openingIsGeometric"]=True

def arch(m):
    c=col(ASSETS["arch"][0])
    box("Level0_ArchTransition_Floor",(0,0,-.06),(8,8,.12),m["deep"],c,0)
    # Piers start at the inner radius to fill the vertical jambs.
    width=4-INNER; center=(4+INNER)/2
    box("Level0_ArchTransition_LeftPier",(-center,0,SPRING/2),(width,DEPTH,SPRING),m["wall"],c)
    box("Level0_ArchTransition_RightPier",(center,0,SPRING/2),(width,DEPTH,SPRING),m["wall"],c)
    head=HEIGHT-(SPRING+OUTER)
    box("Level0_ArchTransition_HeadHeader",(0,0,SPRING+OUTER+head/2),(8,DEPTH,head),m["wall"],c,.008)
    arch_band(m["wall"],c)
    e=empty("Level0_ArchTransition_Origin",c); e["locallyStable"]=True
    coll=[
      {"name":"ArchTransitionFloor","shape":"cuboid","center":[0,-.06,0],"halfExtents":[4,.06,4]},
      {"name":"ArchLeftPier","shape":"cuboid","center":[-center,SPRING/2,0],"halfExtents":[width/2,SPRING/2,DEPTH/2]},
      {"name":"ArchRightPier","shape":"cuboid","center":[center,SPRING/2,0],"halfExtents":[width/2,SPRING/2,DEPTH/2]},
      {"name":"ArchHeadHeader","shape":"cuboid","center":[0,SPRING+OUTER+head/2,0],"halfExtents":[4,head/2,DEPTH/2]}]
    radius=(INNER+OUTER)/2
    for i in range(24):
        a=math.pi*(i+.5)/24; rot=a+math.pi/2; length=radius*math.pi/24
        coll.append({"name":f"ArchBandSegment_{i+1:02d}","shape":"cuboid",
          "center":[round(radius*math.cos(a),6),round(SPRING+radius*math.sin(a),6),0],
          "halfExtents":[round(length/2+.002,6),round((OUTER-INNER)/2,6),DEPTH/2],
          "rotation":[0,0,round(math.sin(rot/2),7),round(math.cos(rot/2),7)]})
    return c,{"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "opening":{"width":INNER*2,"springHeight":SPRING,"innerRadius":INNER,"outerRadius":OUTER,"locallyStable":True},
      "colliders":coll}

def dup(source,target,offset=(0,0,0)):
    for orig in source.objects:
        if orig.type!="MESH": continue
        obj=orig.copy(); obj.data=orig.data; obj.hide_render=False; target.objects.link(obj)
        obj.location=orig.location+Vector(offset); obj.rotation_euler=orig.rotation_euler; obj.scale=orig.scale

def light(name,loc,focus,energy,size,c):
    bpy.ops.object.light_add(type="AREA",location=loc); o=bpy.context.object; move(o,c)
    o.name=name; o.data.energy=energy; o.data.shape="DISK"; o.data.size=size
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat("-Z","Y").to_euler()

def camera(name,loc,focus,scale,c):
    bpy.ops.object.camera_add(location=loc); o=bpy.context.object; move(o,c)
    o.name=name; o.data.type="ORTHO"; o.data.ortho_scale=scale
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat("-Z","Y").to_euler()
    return o

def render(assets):
    scene=bpy.context.scene
    world=scene.world or bpy.data.worlds.new("Level0 preview world"); scene.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.20,.19,.16,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.26
    scene.render.engine="BLENDER_EEVEE_NEXT"; scene.render.resolution_x=1600; scene.render.resolution_y=1200
    scene.render.image_settings.file_format="PNG"; scene.view_settings.view_transform="AgX"
    for src in assets.values(): src.hide_render=True
    p=col("PreviewOnly_Level0_PillarGrid")
    for y in range(4):
        for x in range(4): dup(assets["pillar"],p,((x-1.5)*8,(y-1.5)*8,0))
    light("Pillar fluorescent key",(0,-7,16),(0,0,0),8500,16,p); light("Pillar fill",(15,6,10),(0,0,1),2800,12,p)
    scene.camera=camera("Pillar preview camera",(28,-34,24),(0,0,0),43,p)
    scene.render.filepath=str(OUT/NAMES["pillar"][3]); bpy.ops.render.render(write_still=True)
    q=col("PreviewOnly_Level0_GroupedPits"); dup(assets["pits"],q)
    light("Pit overhead fluorescent",(1,-5,9),(0,0,0),4200,8,q); light("Pit edge fill",(-6,4,5),(0,0,0),1400,5,q)
    scene.camera=camera("Pit preview camera",(9,-11,8),(0,0,-1),10.8,q); p.hide_render=True
    scene.render.filepath=str(OUT/NAMES["pits"][3]); bpy.ops.render.render(write_still=True)
    r=col("PreviewOnly_Level0_Arch"); dup(assets["arch"],r)
    light("Arch fluorescent key",(0,-5,8),(0,0,1.5),4400,7,r); light("Arch fill",(6,3.5,5),(0,0,1.4),1800,4,r)
    scene.camera=camera("Arch preview camera",(8.8,-12.5,6.8),(0,0,1.45),10.5,r); q.hide_render=True
    scene.render.filepath=str(OUT/NAMES["arch"][3]); bpy.ops.render.render(write_still=True)

def write(path,data):
    Path(path).write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")

def export(c,path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in c.objects: o.select_set(True)
    active=next(o for o in c.objects if o.type=="MESH")
    bpy.context.view_layer.objects.active=active
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,
      export_apply=True,export_extras=True,export_animations=False,export_materials="EXPORT",
      export_image_format="AUTO")

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    for c in list(bpy.context.scene.collection.children): bpy.data.collections.remove(c)
    m=materials()
    pillar_collection,pillar_sidecar=pillar(m)
    pit_collection,pit_sidecar=pits(m)
    arch_collection,arch_sidecar=arch(m)
    assets={"pillar":pillar_collection,"pits":pit_collection,"arch":arch_collection}
    sidecars={"pillar":pillar_sidecar,"pits":pit_sidecar,"arch":arch_sidecar}
    source_info=[
      {"asset":"Carpet 016","provider":"ambientCG","license":"CC0 1.0","sourcePage":"https://ambientcg.com/view?id=Carpet016"},
      {"asset":"Wallpaper 001 A","provider":"ambientCG","license":"CC0 1.0","sourcePage":"https://ambientcg.com/view?id=Wallpaper001A"}]
    for key,side in sidecars.items():
        base=NAMES[key][1]
        write(OUT/NAMES[key][1]+".tmp",{}) if False else None
        write(OUT/NAMES[key][1],side)
        write(OUT/NAMES[key][2],{"assetId":f"level0-{key}-structural-module","sourceLore":"https://backrooms-wiki.wikidot.com/level-0",
          "geometrySource":"Project-authored Blender geometry","sourceAssets":source_info,
          "loreBoundary":"Dimensions and construction values are project art direction, not canon specifications.",
          "runtimeStatus":"candidate-not-integrated","productionApproval":"pending-visual-scale-lighting-and-in-engine-physics-review",
          "colliderCount":len(side["colliders"]),"gameplayIncluded":False})
    render(assets)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"level0_structural_anomalies.blend"))
    for key,c in assets.items(): export(c,OUT/NAMES[key][0])
    print(json.dumps({"blend":"level0_structural_anomalies.blend",
      "assets":{k:{"glb":NAMES[k][0],"colliders":len(sidecars[k]["colliders"])} for k in assets}},indent=2))

if __name__=="__main__": main()
