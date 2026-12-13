"""Material variant switching (Phase 4 · T01). Composites keep two material variants per mesh: A (studio / source
look) and B (runtime matcap look). Single-material meshes store obj['mat_A'] / obj['mat_B']; multi-slot meshes
(two-tone eye styles: sclera + pupil in ONE mesh, per-face material index) store JSON lists obj['mat_layers_A'] /
obj['mat_layers_B'] in slot order. Every renderer / validator / exporter switches through set_variant()."""
from __future__ import annotations

import json

import bpy


def names(obj, variant):
    if f"mat_layers_{variant}" in obj:
        return json.loads(obj[f"mat_layers_{variant}"])
    return [obj[f"mat_{variant}"]]


def set_slots(obj, mats):
    """Replace the material slots IN PLACE (materials.clear() resets every face's material index to 0, which
    would merge the pupil into the sclera)."""
    me = obj.data
    while len(me.materials) > len(mats):
        me.materials.pop()
    for i, m in enumerate(mats):
        if i < len(me.materials):
            me.materials[i] = m
        else:
            me.materials.append(m)


def set_variant(obj, variant):
    set_slots(obj, [bpy.data.materials[n] for n in names(obj, variant)])


def has_variants(obj):
    return "mat_A" in obj or "mat_layers_A" in obj
