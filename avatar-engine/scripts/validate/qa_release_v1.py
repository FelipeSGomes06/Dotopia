"""DOTOPIA V1 release candidate — essential QA (cheap, automated). Reimports every GLB of exports/release-v1-rc.

  blender -b --factory-startup --python scripts/validate/qa_release_v1.py

Per GLB: imports (fresh scene), meshes present and finite, rig nodes (14 bones), morph targets (faces: blink/hide +
relax_*; bunny body: ear sway), material extras (dotopia_runtime_material), triangle count.
Per body (composition check, glTF reimport): body + each accessory -> accessory placement (crown above the top, bow tie
on the lower front), min distance accessory -> runtime body mesh (crown band seat <= 8 mm sink, bow tie >= 0.4 mm,
headphones >= 0), Oval/Dot face vs accessory distance.
Catalog: every V1 id has its files; textures referenced by materials.v1.json exist.
Output: previews/release-v1-rc/validation/qa_release_v1.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia.meshsdf import MeshSDF  # noqa: E402

REL = ROOT / "exports" / "release-v1-rc"
OUT = ROOT / "previews/release-v1-rc/validation/qa_release_v1.json"
BONES = {"root", "hover", "body_motion", "body", "face", "eyes_gaze", "eye_left", "eye_right", "glasses_anchor",
         "head_anchor", "left_anchor", "right_anchor", "bottom_anchor", "secondary_motion"}
BODIES = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
          "rounded_polygon", "rounded_diamond"]


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = time.time()
    res = bpy.ops.import_scene.gltf(filepath=str(path))
    for a in bpy.data.objects:   # compare every file in the REST pose (importers start different clips at frame 1)
        if a.type == "ARMATURE":
            a.animation_data_clear()
            a.data.pose_position = "REST"
        if a.type == "MESH" and a.data.shape_keys:
            for kb in a.data.shape_keys.key_blocks[1:]:
                kb.value = 0.0
            if a.data.shape_keys.animation_data:
                a.data.shape_keys.animation_data_clear()
    bpy.context.view_layer.update()
    return res, time.time() - t


def world_verts(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    polys = [list(p.vertices) for p in me.polygons]
    M = np.array(o.matrix_world)
    o.evaluated_get(dg).to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], polys


def inspect(path):
    res, dt = load(path)
    # only meshes attached to the rig: the glTF importer adds an unparented 'Icosphere' as bone display shape
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is not None]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    bones = set(arms[0].data.bones.keys()) if arms else {o.name for o in bpy.data.objects if o.type == "EMPTY"}
    r = {"import": "FINISHED" in res, "import_s": round(dt, 2), "meshes": {}, "rig_bones": len(bones & BONES),
         "rig_ok": BONES <= bones}
    for o in meshes:
        v, polys = world_verts(o)
        keys = [k.name for k in o.data.shape_keys.key_blocks[1:]] if o.data.shape_keys else []
        mats = [m.name for m in o.data.materials if m]
        extras = [bool(m.get("dotopia_runtime_material")) for m in o.data.materials if m]
        r["meshes"][o.name] = {"verts": len(v), "tris": sum(len(p) - 2 for p in polys), "finite": bool(np.isfinite(v).all()),
                               "morphs": keys, "materials": mats, "material_extras": all(extras) if extras else False,
                               "parent_bone": o.parent_bone or None, "bbox": [np.round(v.min(0), 4).tolist(), np.round(v.max(0), 4).tolist()]}
    r["ok"] = bool(r["import"] and r["rig_ok"] and meshes and all(m["finite"] and m["verts"] > 0 and m["material_extras"]
                                                                   for m in r["meshes"].values()))
    return r


def gather(path, pred=lambda n: True):
    load(path)
    vs, ps, off = [], [], 0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is not None and pred(o.name):
            v, p = world_verts(o)
            vs.append(v)
            ps += [[i + off for i in q] for q in p]
            off += len(v)
    return (np.concatenate(vs), ps) if vs else (np.zeros((0, 3)), [])


def min_dist(a, b):
    best = np.inf
    for i in range(0, len(a), 400):
        best = min(best, float(np.linalg.norm(a[i:i + 400, None] - b[None], axis=2).min()))
    return best


ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY_BODY = ARGV[ARGV.index("--only-body") + 1] if "--only-body" in ARGV else None   # targeted re-check
ONLY_ACC = ARGV[ARGV.index("--only-acc") + 1] if "--only-acc" in ARGV else None


def main():
    t0 = time.time()
    rep = {"date": "2026-12-12", "glb": {}, "composition": {}, "catalog": {}, "summary": {}}
    for p in sorted(REL.rglob("*.glb")):
        rel = str(p.relative_to(REL)).replace("\\", "/")
        if ONLY_BODY and not (rel.endswith(f"__{ONLY_BODY}.glb") and (not ONLY_ACC or f"/{ONLY_ACC}/" in rel)):
            continue
        r = inspect(p)
        if "/faces/" in rel:
            for n, m in r["meshes"].items():
                need = {"blink", "hide"} if n.startswith("eyes_") else {"relax_mid", "relax_line", "relax_vanish"}
                m["morphs_ok"] = need <= set(m["morphs"])
            r["ok"] = r["ok"] and all(m["morphs_ok"] for m in r["meshes"].values())
        if rel.endswith("body_bunny.glb"):
            r["ok"] = r["ok"] and all({"ear_left_sway", "ear_right_sway"} <= set(m["morphs"]) for m in r["meshes"].values())
        rep["glb"][rel] = r
        print("GLB", "OK " if r["ok"] else "FAIL", rel, flush=True)
    H = 0.75
    for k in ([ONLY_BODY] if ONLY_BODY else BODIES):
        bv, bp = gather(REL / f"models/bodies/body_{k}.glb")
        f = MeshSDF(bv, bp)
        top = bv[:, 2].max()   # the glTF importer brings the scene back to Blender axes (Z up, front -Y)
        fronts = {}
        for st in ("oval", "dot"):
            fronts[st] = gather(REL / f"models/faces/eyes_{st}/face_{st}__{k}.glb")[0]
        c = {}
        for acc in ([ONLY_ACC] if ONLY_ACC else ("acc_headphones", "acc_crown", "acc_bow_tie")):
            av, _ = gather(REL / f"models/accessories/{acc}/{acc}__{k}.glb")
            d = f(av)
            rec = {"min_body_m": round(float(d.min()), 5),
                   "face_min_m": round(min(min_dist(av[::2], fronts["oval"]), min_dist(av[::2], fronts["dot"])), 4),
                   "centroid_blender": np.round(av.mean(0), 4).tolist()}
            if acc == "acc_crown":   # crown centroid near/above the body top, band seat <= 8 mm
                rec["placement_ok"] = bool(av.mean(0)[2] > H + 0.2 and av[:, 2].min() > H)   # upper body, above the centre
                rec["clearance_ok"] = rec["min_body_m"] >= -0.0085
            elif acc == "acc_bow_tie":   # front (-Y), below the body centre
                rec["placement_ok"] = bool(av.mean(0)[1] < 0 and av.mean(0)[2] < H)
                rec["clearance_ok"] = rec["min_body_m"] >= 0.0004
            else:
                rec["placement_ok"] = True
                rec["clearance_ok"] = rec["min_body_m"] >= 0.0
            rec["face_ok"] = rec["face_min_m"] >= 0.008
            rec["ok"] = rec["placement_ok"] and rec["clearance_ok"] and rec["face_ok"]
            c[acc] = rec
            print("COMP", "OK " if rec["ok"] else "FAIL", k, acc, json.dumps(rec), flush=True)
        rep["composition"][f"body_{k}"] = c
    man = json.loads((REL / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    cat = json.loads((REL / "catalog/catalog.v1.json").read_text(encoding="utf-8"))
    paths = {i["path"] for i in man["files"]}
    miss = []
    for b in cat["release_v1"]["bodies"]:
        k = b[5:]
        for need in (f"models/bodies/{b}.glb", f"models/faces/eyes_oval/face_oval__{k}.glb",
                     f"models/faces/eyes_dot/face_dot__{k}.glb", f"contracts/bodies/{b}.contract.json",
                     *(f"models/accessories/{a}/{a}__{k}.glb" for a in cat["release_v1"]["accessories"] if a != "acc_none")):
            if need not in paths:
                miss.append(need)
    mats = json.loads((REL / "materials/materials.v1.json").read_text(encoding="utf-8"))
    tex = [v for m in mats.values() if isinstance(m, dict) for kk, v in m.items()
           if isinstance(v, str) and v.startswith("textures/")]
    rep["catalog"] = {"missing_assets": miss, "textures_referenced": tex,
                      "textures_missing": [t for t in tex if not (REL / t).exists()],
                      "colors": len(mats["colors"]), "ok": not miss and all((REL / t).exists() for t in tex)}
    g_ok = sum(r["ok"] for r in rep["glb"].values())
    c_all = [r for c in rep["composition"].values() for r in c.values()]
    rep["summary"] = {"glb_ok": f"{g_ok}/{len(rep['glb'])}", "composition_ok": f"{sum(r['ok'] for r in c_all)}/{len(c_all)}",
                      "catalog_ok": rep["catalog"]["ok"], "seconds": round(time.time() - t0, 1)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if ONLY_BODY:   # targeted re-check: own file + merged into the full report (entries replaced, marked)
        OUT.with_name(f"qa_release_v1__{ONLY_BODY}_{ONLY_ACC or 'all'}.json").write_text(
            json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
        full = json.loads(OUT.read_text(encoding="utf-8"))
        full["glb"].update(rep["glb"])
        for kb, c in rep["composition"].items():
            full["composition"].setdefault(kb, {}).update(c)
        full["catalog"] = rep["catalog"]
        g_all = list(full["glb"].values())
        c_all2 = [r for c in full["composition"].values() for r in c.values()]
        full["summary"] = {"glb_ok": f"{sum(r['ok'] for r in g_all)}/{len(g_all)}",
                           "composition_ok": f"{sum(r['ok'] for r in c_all2)}/{len(c_all2)}",
                           "catalog_ok": full["catalog"]["ok"], "seconds": full["summary"].get("seconds")}
        full.setdefault("targeted_rechecks", []).append({"body": ONLY_BODY, "acc": ONLY_ACC, "date": "2026-12-12",
                                                         "summary": rep["summary"]})
        rep = full
    OUT.write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    print("QA_SUMMARY", json.dumps(rep["summary"]), flush=True)


main()
