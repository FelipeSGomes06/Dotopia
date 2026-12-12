"""DOTOPIA V1 release candidate — assemble the canonical V1 asset folder (stdlib only).

  C:/Python314/python.exe scripts/package/assemble_release_v1.py

Copies (byte for byte) the canonical V1 assets into exports/release-v1-rc/ and writes RELEASE_MANIFEST.json:
  bodies ×11 + Oval faces ×11 + headphones ×11  <- sealed exports/experimental/phase-03-task-04
  Dot faces ×11                                 <- sealed exports/experimental/phase-04-task-01
  Crown ×11 + Bow Tie ×11 + 8 sample avatars    <- exports/experimental/release-v1-rc (V1 sprint, 2026-12-12)
  contracts, catalog (+ V1 subset, config schema, default config), materials, colours, textures, expression contract,
  accessory attachment metadata, runtime face fitting (gaze limits per body × style).
Nothing from Phase 4 · T02 (deferred) is copied. Sealed folders are only read.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
from dotopia import expressions  # noqa: E402

OUT = ROOT / "exports" / "release-v1-rc"
P3 = ROOT / "exports/experimental/phase-03-task-04"
P4 = ROOT / "exports/experimental/phase-04-task-01"
RC = ROOT / "exports/experimental/release-v1-rc"
BODIES = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
          "rounded_polygon", "rounded_diamond"]
GLB_STATUS = "release-candidate: formato GLB do contrato EXPERIMENTAL (ADR-0004) ainda não confirmado no renderer do mod"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if OUT.exists():   # copies of sealed (read-only) files: clear the flag before deleting
        shutil.rmtree(OUT, onexc=lambda fn, p, e: (os.chmod(p, stat.S_IWRITE), fn(p)))
    items, missing = [], []

    def put(src: Path, rel: str, kind: str, asset_id: str, origin: str, **extra):
        if not src.exists():
            missing.append(str(src.relative_to(ROOT)))
            return
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)   # bytes only (sealed sources are read-only; the release copy is not)
        items.append({"path": rel, "kind": kind, "id": asset_id, "bytes": dst.stat().st_size, "sha256": sha(dst),
                      "source": str(src.relative_to(ROOT)).replace("\\", "/"), "origin": origin, **extra})

    for k in BODIES:
        put(P3 / f"body_{k}.experimental.glb", f"models/bodies/body_{k}.glb", "glb_body", f"body_{k}", "phase-03-task-04 (selada)")
        put(P3 / f"face_oval_relaxed__{k}.experimental.glb", f"models/faces/eyes_oval/face_oval__{k}.glb", "glb_face",
            f"eyes_oval@body_{k}", "phase-03-task-04 (selada)")
        put(P4 / f"face_dot_relaxed__{k}.experimental.glb", f"models/faces/eyes_dot/face_dot__{k}.glb", "glb_face",
            f"eyes_dot@body_{k}", "phase-04-task-01 (selada)")
        put(P3 / f"acc_headphones__{k}.experimental.glb", f"models/accessories/acc_headphones/acc_headphones__{k}.glb",
            "glb_accessory", f"acc_headphones@body_{k}", "phase-03-task-04 (selada)")
        for acc in ("acc_crown", "acc_bow_tie"):
            put(RC / f"{acc}__{k}.experimental.glb", f"models/accessories/{acc}/{acc}__{k}.glb", "glb_accessory",
                f"{acc}@body_{k}", "release-v1-rc (sprint V1)")
        put(ROOT / f"source/bodies/contracts/body_{k}.contract.json", f"contracts/bodies/body_{k}.contract.json",
            "contract", f"body_{k}", "source")
    for g in sorted(RC.glob("v1_mix__*.experimental.glb")):
        put(g, f"samples/{g.name.replace('.experimental', '')}", "glb_sample_avatar", g.name.split(".")[0],
            "release-v1-rc (sprint V1)", note="avatar completo de teste (composição de exemplo; não é preset oficial)")
    for acc in ("acc_crown", "acc_bow_tie"):
        put(ROOT / f"source/accessories/{acc}.attachment.json", f"contracts/accessories/{acc}.attachment.json",
            "attachment", acc, "source (acc_v1.py)")
    # catalog + config
    for src, rel in (("catalog/catalog.json", "catalog/catalog.json"), ("schemas/catalog.schema.json", "catalog/catalog.schema.json"),
                     ("schemas/companion-config.v1.schema.json", "catalog/companion-config.v1.schema.json"),
                     ("catalog/default-companion-config.v1.json", "catalog/default-companion-config.v1.json"),
                     ("schemas/body-attachment-contract.schema.json", "contracts/body-attachment-contract.schema.json")):
        put(ROOT / src, rel, "metadata", Path(src).stem, "source")
    cat = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))
    v1 = {"_doc": "Subconjunto V1 do catálogo (itens com release 'v1'). Fonte única de IDs: catalog.json.",
          "catalog_version": cat.get("catalog_version"), "release_v1": cat["release_v1"]}
    for sec in ("bodies", "eyes", "eyewear", "accessories", "colors", "materials", "expressions"):
        v1[sec] = [x for x in cat[sec] if x.get("release") == "v1"]
    (OUT / "catalog").mkdir(parents=True, exist_ok=True)
    (OUT / "catalog/catalog.v1.json").write_text(json.dumps(v1, indent=2, ensure_ascii=False), encoding="utf-8")
    items.append({"path": "catalog/catalog.v1.json", "kind": "metadata", "id": "catalog_v1", "origin": "gerado",
                  "bytes": (OUT / "catalog/catalog.v1.json").stat().st_size, "sha256": sha(OUT / "catalog/catalog.v1.json")})
    colors = {c["id"]: {"srgb": c["srgb"], "measured_swatch": c.get("measured_swatch")} for c in cat["colors"]}
    # materials / textures
    for f in ("mat_fuzzy.params.json", "accessory_finishes.json", "golden_sphere_shading.json"):
        put(ROOT / "source/materials" / f, f"materials/{f}", "material", Path(f).stem, "source")
    for f in sorted((ROOT / "source/materials").glob("*.png")) + sorted((ROOT / "source/materials/textures").glob("*.png")):
        put(f, f"textures/{f.name}", "texture", f.stem, "source")
    sys.path.insert(0, str(ROOT / "scripts" / "lib"))
    mats = {"_doc": "Definições de material V1 (fonte: dotopia.materials / dotopia.fuzzy). Cor do corpo = colors[id].srgb "
                    "(converter para linear no shader). mat_smooth = padrão e fallback.",
            "colors": colors,
            "mat_smooth": {"technique": "matcap", "matcap": "textures/matcap_smooth_golden.png", "fallback": True},
            "mat_fuzzy": {"technique": "matcap_split", "diffuse": "textures/matcap_fuzzy_diffuse.png",
                          "highlight": "textures/matcap_fuzzy_highlight.png", "detail": "textures/tex_fuzzy_detail.png",
                          "optional_shells": "textures/tex_fur_shell.png", "params": "materials/mat_fuzzy.params.json",
                          "fallback": "mat_smooth"},
            "accessories": {"technique": "matcap_split", "diffuse": "textures/matcap_accessory_diffuse.png",
                            "highlight": "textures/matcap_accessory_highlight.png",
                            "finishes": "materials/accessory_finishes.json",
                            "parts": {"acc_headphones.frame": ["#2A2A30", "satin"], "acc_headphones.cushion": ["#1E1E23", "matte"],
                                      "acc_crown.gold": ["#E8B33F", "polished"], "acc_bow_tie.satin": ["#141418", "satin"]},
                            "_doc": "cor própria do acessório (não segue a cor do corpo; sem customização de cor no V1)"}}
    try:
        from dotopia import materials as M   # stdlib-safe? (pure dicts) — fall back to the literal table above
        mats["accessories"]["parts"] = {k: list(v) for k, v in M.ACCESSORY_PARTS.items()
                                        if k.split(".")[0] in ("acc_headphones", "acc_crown", "acc_bow_tie")}
        mats["accessories"]["finish_params"] = M.ACCESSORY["finishes"]
    except Exception as e:   # noqa: BLE001
        mats["accessories"]["_note"] = f"tabela literal (import de dotopia.materials falhou fora do Blender: {type(e).__name__})"
    (OUT / "materials").mkdir(parents=True, exist_ok=True)
    (OUT / "materials/materials.v1.json").write_text(json.dumps(mats, indent=2, ensure_ascii=False), encoding="utf-8")
    items.append({"path": "materials/materials.v1.json", "kind": "material", "id": "materials_v1", "origin": "gerado",
                  "bytes": (OUT / "materials/materials.v1.json").stat().st_size, "sha256": sha(OUT / "materials/materials.v1.json")})
    # expression contract
    (OUT / "contracts").mkdir(parents=True, exist_ok=True)
    (OUT / "contracts/expressions.v1.json").write_text(json.dumps(expressions.contract(), indent=2), encoding="utf-8")
    items.append({"path": "contracts/expressions.v1.json", "kind": "contract", "id": "expressions", "origin": "gerado (dotopia.expressions)",
                  "bytes": (OUT / "contracts/expressions.v1.json").stat().st_size, "sha256": sha(OUT / "contracts/expressions.v1.json")})
    # runtime face fitting: gaze limits per body x style
    comp = json.loads((ROOT / "previews/phase-03-task-04/components.json").read_text(encoding="utf-8"))
    es = json.loads((ROOT / "previews/phase-04-task-01/eye_styles.json").read_text(encoding="utf-8"))
    fit = {"_doc": "Limites de olhar por combinação corpo × estilo (graus: yaw, pitch, roll), lidos dos registros de build "
                   "selados. O renderer limita o olhar a estes valores; a tabela de olhar completa vem nos extras do GLB do rosto.",
           "units": "deg", "bodies": {}}
    for k in BODIES:
        g = comp.get(f"gaze_{k}", {})
        d = es.get(f"eyes_dot__{k}", {})
        fit["bodies"][f"body_{k}"] = {"eyes_oval": {"limits_deg": g.get("limits_deg")},
                                      "eyes_dot": {"limits_deg": d.get("limits_deg"),
                                                   "gaze_correctives": bool(d.get("gaze_corrective"))}}
    (OUT / "contracts/face_fitting.v1.json").write_text(json.dumps(fit, indent=2), encoding="utf-8")
    items.append({"path": "contracts/face_fitting.v1.json", "kind": "contract", "id": "face_fitting", "origin": "gerado",
                  "bytes": (OUT / "contracts/face_fitting.v1.json").stat().st_size, "sha256": sha(OUT / "contracts/face_fitting.v1.json")})
    # handoff
    put(ROOT / "docs/architecture/runtime-integration-handoff.md", "docs/runtime-integration-handoff.md", "doc", "handoff", "docs")
    need = {"glb_body": 11, "glb_face": 22, "glb_accessory": 33}
    counts = {k: sum(1 for i in items if i["kind"] == k) for k in need}
    man = {"release": "DOTOPIA V1 asset release candidate", "date": "2026-12-12", "status": GLB_STATUS,
           "canonical_v1": {"bodies": 11, "eyes": ["eyes_oval", "eyes_dot"], "accessories": ["acc_none", "acc_headphones", "acc_crown", "acc_bow_tie"],
                            "colors": 10, "materials": ["mat_smooth", "mat_fuzzy"], "theoretical_combinations": 1760},
           "not_included": "Fase 4 · T02 (adiada): Round, Vertical Pupil, Winged, Starry, Ringed, Half-lidded; óculos; demais acessórios; avatares especiais",
           "counts": counts, "expected": need, "missing_sources": missing,
           "complete": not missing and all(counts[k] == v for k, v in need.items()),
           "files": items}
    (OUT / "RELEASE_MANIFEST.json").write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    print("RELEASE", "COMPLETE" if man["complete"] else "INCOMPLETE", counts, "missing:", missing, "files:", len(items),
          "MiB:", round(sum(i["bytes"] for i in items) / 2**20, 2))


main()
