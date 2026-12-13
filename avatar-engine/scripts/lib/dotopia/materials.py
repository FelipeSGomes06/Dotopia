"""Shared material library (Phase 2 · T02): accessory finishes + one place that builds every runtime
material resource. All runtime materials except the approved legacy mat_smooth use the shared
"matcap split" shader (shading.material_matcap_split):

    colour = D(n) * albedo * detail + S(n) * spec_level

Accessory finishes are defined by a spec level only; the albedo is the accessory's own colour and never
the body colour. Dark accessories read as volume through the NEUTRAL S term (highlight streak, soft lobe,
rim) instead of being brightened.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import fuzzy, shading

ROOT = Path(__file__).resolve().parents[3]
MAT_DIR = ROOT / "source/materials"
ACC_D = MAT_DIR / "matcap_accessory_diffuse.png"
ACC_S = MAT_DIR / "matcap_accessory_highlight.png"
ACCESSORY = {
    # neutral highlight shared by every accessory finish (measured key + streak of the Phase 1 light)
    "spec": {"p": 28.0, "lobe": 0.55, "blob": 0.9, "blob_soft": 1.25, "rim": 0.22, "rim_power": 3.0,
             "chroma": 0.2},   # T02: warm key hue desaturated -> black reads as plastic, not gold/olive metal
    "finishes": {
        "satin": {"spec_level": 0.30, "roughness": 0.5, "specular": 0.35, "_doc": "plástico acetinado (moldura)"},
        "matte": {"spec_level": 0.13, "roughness": 0.85, "specular": 0.15, "_doc": "almofada / tecido fosco"},
        "polished": {"spec_level": 0.45, "roughness": 0.3, "specular": 0.5, "_doc": "V1: metal polido estilizado (coroa)"},
    },
}
# accessory part -> (colour hex, finish). Colours are the accessory's own (not catalog body colours).
ACCESSORY_PARTS = {
    "acc_headphones.frame": ("#141418", "satin"),
    "acc_headphones.cushion": ("#1E1E23", "matte"),
    "acc_crown.gold": ("#E8B33F", "polished"),      # V1 release sprint: dourado (cor própria do acessório)
    "acc_bow_tie.satin": ("#141418", "satin"),      # V1: gravata escura (ref_01: sapo, triângulo)
}


def build_runtime_resources(lighting: dict) -> dict:
    """Textures + matcaps for every shared runtime material. Deterministic; returns paths/stats."""
    info = {"textures": {k: (str(v) if isinstance(v, Path) else v) for k, v in fuzzy.make_textures().items()}}
    fuzzy.make_matcap(lighting, MAT_DIR / "matcap_fuzzy.png")                    # legacy (shells)
    fuzzy.make_matcap_split(lighting, fuzzy.MATCAP_D, fuzzy.MATCAP_S)           # runtime fuzzy
    shading.matcap_split_images(lighting, ACC_D, ACC_S, ACCESSORY["spec"])       # runtime accessories
    info["matcaps"] = [str(p.relative_to(ROOT)) for p in (MAT_DIR / "matcap_fuzzy.png", fuzzy.MATCAP_D, fuzzy.MATCAP_S,
                                                          ACC_D, ACC_S)]
    (MAT_DIR / "accessory_finishes.json").write_text(json.dumps(ACCESSORY, indent=2, ensure_ascii=False), encoding="utf-8")
    return info


def material_accessory(name: str, part: str):
    """(source studio material, runtime matcap-split material) for an accessory part."""
    hexv, finish = ACCESSORY_PARTS[part]
    f = ACCESSORY["finishes"][finish]
    a = shading.material_studio(f"{name}__studio", hexv, f["roughness"], f["specular"])
    b = shading.material_matcap_split(f"{name}__matcap", hexv, ACC_D, ACC_S, f["spec_level"])
    b["finish"] = finish
    return a, b
