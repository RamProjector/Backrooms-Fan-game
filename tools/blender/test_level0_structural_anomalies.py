"""Offline regression tests for Level 0 structural modules."""
import json,math,struct,tempfile,unittest
from pathlib import Path
from validate_level0_structural_anomalies import pillar,pits,arch

def write_glb(path,names):
    count=20
    doc={"asset":{"version":"2.0"},"nodes":[{"name":n,"mesh":i%count} for i,n in enumerate(names)],
      "meshes":[{"name":f"M{i}","primitives":[{"attributes":{"POSITION":i},"indices":i,"material":0}]} for i in range(count)],
      "accessors":[{"count":900} for _ in range(count)],
      "materials":[{"pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":2}},
        "normalTexture":{"index":1},"occlusionTexture":{"index":3}}],
      "textures":[{"source":i} for i in range(4)],"images":[{"bufferView":i,"mimeType":"image/jpeg"} for i in range(4)]}
    raw=json.dumps(doc,separators=(",",":")).encode(); raw+=b" " *((4-len(raw)%4)%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,20+len(raw))+struct.pack("<II",len(raw),0x4E4F534A)+raw)

def pillar_data():
    return {"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "module":{"cellWidth":8.0,"cellDepth":8.0,"repeatMode":"regular-grid"},
      "colliders":[{"name":"Floor","shape":"cuboid","center":[0,-.06,0],"halfExtents":[4,.06,4]},
       {"name":"Pillar","shape":"cuboid","center":[0,1.6,0],"halfExtents":[.55,1.6,.55]}]}

def pits_data():
    opens=[]; coll=[]; centers=(-2.4,0,2.4); radii=((.55,.74,.62),(.86,.57,.76),(.68,.91,.59)); half=1.2
    for row,cy in enumerate(centers):
      for col,cx in enumerate(centers):
        i=row*3+col+1; pid=f"Pit_{i:02d}"; r=radii[row][col]+.045; strip=half-r
        opens.append({"id":pid,"center":[cx,0,-cy],"radius":r,"hasBottom":False})
        for n,sgn in (("Top",1),("Bottom",-1)):
          off=sgn*(r+half)/2
          coll.append({"name":f"{pid}_{n}","shape":"cuboid","center":[cx,-.06,-(cy+off)],
            "halfExtents":[half,.06,strip/2],"pitId":pid})
        for n,sgn in (("Right",1),("Left",-1)):
          off=sgn*(r+half)/2
          coll.append({"name":f"{pid}_{n}","shape":"cuboid","center":[cx+off,-.06,-cy],
            "halfExtents":[strip/2,.06,r],"pitId":pid})
    return {"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "cluster":{"openingCount":9,"noBottom":True,"openings":opens},"colliders":coll}

def arch_data():
    inner,outer,spring,depth=.9,1.12,2.05,.24; width=4-inner; center=(4+inner)/2
    coll=[{"name":"Floor","shape":"cuboid","center":[0,-.06,0],"halfExtents":[4,.06,4]},
      {"name":"ArchLeftPier","shape":"cuboid","center":[-center,spring/2,0],"halfExtents":[width/2,spring/2,depth/2]},
      {"name":"ArchRightPier","shape":"cuboid","center":[center,spring/2,0],"halfExtents":[width/2,spring/2,depth/2]},
      {"name":"Header","shape":"cuboid","center":[0,3.285,0],"halfExtents":[4,.115,depth/2]}]
    r=(inner+outer)/2
    for i in range(24):
      a=math.pi*(i+.5)/24; rot=a+math.pi/2
      coll.append({"name":f"ArchBandSegment_{i+1:02d}","shape":"cuboid",
       "center":[r*math.cos(a),spring+r*math.sin(a),0],
       "halfExtents":[r*math.pi/24/2+.002,(outer-inner)/2,depth/2],
       "rotation":[0,0,math.sin(rot/2),math.cos(rot/2)]})
    return {"schemaVersion":1,"coordinateSystem":"glTF Y-up","units":"meters","bodyType":"fixed",
      "opening":{"width":1.8,"springHeight":spring,"innerRadius":inner,"outerRadius":outer},"colliders":coll}

class Tests(unittest.TestCase):
  def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); p=Path(self.tmp.name)
    self.pg,self.gg,self.ag=p/"p.glb",p/"g.glb",p/"a.glb"
    self.pj,self.gj,self.aj=p/"p.json",p/"g.json",p/"a.json"
    write_glb(self.pg,["Level0_PillarGridCell_Origin","Level0_PillarGridCell_Floor","Level0_PillarGridCell_Pillar"])
    write_glb(self.gg,["Level0_PitCluster_Origin",*[f"Level0_PitCluster_Shaft_{i:02d}" for i in range(1,10)],
      *[f"Level0_PitCluster_FloorTile_{i:02d}" for i in range(1,10)]])
    write_glb(self.ag,["Level0_ArchTransition_Origin","Level0_ArchTransition_Floor","Level0_ArchTransition_LeftPier",
      "Level0_ArchTransition_RightPier","Level0_ArchTransition_HeadHeader","Level0_ArchTransition_ArchBand"])
    self.pj.write_text(json.dumps(pillar_data())); self.gj.write_text(json.dumps(pits_data())); self.aj.write_text(json.dumps(arch_data()))
  def tearDown(self): self.tmp.cleanup()
  def test_pillar_regular_grid(self): self.assertEqual(pillar(self.pg,self.pj)["cellWidthMeters"],8)
  def test_pit_group_has_no_bottom(self): self.assertEqual(pits(self.gg,self.gj)["bottomMeshes"],0)
  def test_pit_collider_does_not_cover_opening(self):
    d=pits_data(); d["colliders"][0]["center"][2]=2.4; self.gj.write_text(json.dumps(d))
    with self.assertRaisesRegex(ValueError,"overlaps the open shaft"): pits(self.gg,self.gj)
  def test_rejects_pit_bottom_node(self):
    write_glb(self.gg,["Level0_PitCluster_Origin",*[f"Level0_PitCluster_Shaft_{i:02d}" for i in range(1,10)],
      *[f"Level0_PitCluster_FloorTile_{i:02d}" for i in range(1,10)],"Level0_PitCluster_PitBottom_01"])
    with self.assertRaisesRegex(ValueError,"modeled shaft bottom"): pits(self.gg,self.gj)
  def test_arch_has_opening_and_jambs(self): self.assertEqual(arch(self.ag,self.aj)["verticalJambs"],2)
  def test_arch_rejects_colliders_inside_opening(self):
    d=arch_data(); d["colliders"][4]["halfExtents"][1]=.3; self.aj.write_text(json.dumps(d))
    with self.assertRaisesRegex(ValueError,"intrudes into arch opening"): arch(self.ag,self.aj)
  def test_arch_rejects_missing_jamb(self):
    d=arch_data(); d["colliders"].pop(1); self.aj.write_text(json.dumps(d))
    with self.assertRaisesRegex(ValueError,"both lower vertical"): arch(self.ag,self.aj)
if __name__=="__main__": unittest.main()
