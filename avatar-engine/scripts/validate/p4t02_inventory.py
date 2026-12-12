"""Phase 4 · T02 — coverage inventory, geometry targets, runtime metrics, consolidation backlog (system Python, stdlib).

    C:/Python314/python.exe scripts/validate/p4t02_inventory.py

Reads only what the chain produced (never claims a test that has no output file):
  <T02>/eye_styles.json, <T02>/compositions.json, <T02>/validation/validation_eye_styles.json,
  <T02>/face_regression/<comp>_B/face_regression.json, <T02>/small_size_mask/<comp>/small_size_mask.json,
  <T02>/final|expr|gaze renders; T01 (sealed) evidence for eyes_dot (face not rebuilt in T02).
Writes <T02>/validation/: coverage_inventory.json, geometry_targets.json, runtime_metrics.json,
  consolidation_backlog.json, compact_summary.txt
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "previews/phase-04-task-02"
P1 = ROOT / "previews/phase-04-task-01"
V = P / "validation"
V.mkdir(parents=True, exist_ok=True)

STYLES = ["eyes_oval", "eyes_round", "eyes_dot", "eyes_vertical_pupil", "eyes_winged", "eyes_starry", "eyes_ringed",
          "eyes_half_lidded"]
NEW = STYLES[4:]
REBUILT = ["eyes_round", "eyes_vertical_pupil"]
BODIES = ["sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly", "rosette",
          "rounded_polygon", "rounded_diamond"]
SHORT = {"rounded_triangle": "triangle", "rounded_polygon": "polygon", "rounded_diamond": "diamond"}
MAX_SRC, RT_STRICT, RT_PROV, CLEAR = 0.001, 0.001, 0.0015, 0.0006


def J(p):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def comp_name(style, body, comps):
    pre = f"{style}__{SHORT.get(body, body)}_"
    return next((n for n in comps if n.startswith(pre) and n.endswith("_smooth")), None)


def lines(path):
    p = ROOT / path
    return [x.strip() for x in p.read_text(encoding="utf-8").split("\n") if x.strip()] if p.exists() else []


def main():
    rec = J(P / "eye_styles.json") or {}
    rec1 = J(P1 / "eye_styles.json") or {}
    comps = list(((J(P / "compositions.json") or {}).get("_combos") or {}).keys())
    comps1 = list(((J(P1 / "compositions.json") or {}).get("_combos") or {}).keys())
    val = J(V / "validation_eye_styles.json") or {"checks": {}, "info": {}}
    checks = val.get("checks", {})
    built_t02 = set()
    for lg in (P / "logs").glob("s[12]_build_*.log"):
        for m in re.finditer(r"^STYLE_BUILT (\S+) (\S+) ", lg.read_text(encoding="utf-8", errors="replace"), re.M):
            built_t02.add(f"{m.group(1)}__{m.group(2)}")
    inv, counts = {}, {"tested_pass": 0, "tested_fail": 0, "reused": 0, "deferred": 0, "missing": 0}
    for st in STYLES[1:]:
        for b in BODIES:
            key = f"{st}__{b}"
            c = comp_name(st, b, comps) or comp_name(st, b, comps1)
            row = {"style": st, "body": b, "composition": c}
            if st == "eyes_dot":
                row["face_source"] = "reused_T01 (face builder path unchanged; sealed T01 face file)"
            elif key in built_t02:
                row["face_source"] = "rebuilt_T02" if st in REBUILT else "new_T02"
            else:
                row["face_source"] = "missing"
            r = rec.get(key) or (rec1.get(key) if st == "eyes_dot" else None)
            if r:
                st_ = (r.get("steps") or [{}])[-1]
                row["limits_deg"] = r.get("limits_deg")
                row["src_float_mm"] = round(1e3 * st_.get("src_float_m", float("nan")), 3) if st_ else None
                row["rt_float_mm"] = round(1e3 * st_.get("rt_float_m", float("nan")), 3) if st_ else None
                row["runtime_float_exception"] = bool(r.get("runtime_float_exception"))
            tests = {}
            mine = {k: v for k, v in checks.items() if c and k.endswith("." + c) or (c and f".{c}." in k)}
            if mine:
                fam = {}
                for k, v in mine.items():
                    f_ = ".".join(k.split(".")[:2])
                    fam[f_] = fam.get(f_, True) and bool(v.get("pass"))
                tests["validate_avatar"] = {"executed": True, "families": fam, "pass": all(fam.values()),
                                            "failed": sorted(k for k, ok in fam.items() if not ok)}
            else:
                tests["validate_avatar"] = {"executed": False}
            fr = J(P / f"face_regression/{c}_B/face_regression.json") if c else None
            tests["face_regression_B"] = ({"executed": True, "pass": bool(fr["pass"]), "failures": len(fr.get("failures", []))}
                                          if fr else {"executed": False})
            sm = J(P / f"small_size_mask/{c}/small_size_mask.json") if c else None
            if sm:
                res = sm.get("results", {})
                tests["small_size"] = {"executed": True, **{f"aa_{px}": bool(res.get(f"three_quarter:{px}:aa", {}).get("pass"))
                                                            for px in (32, 64, 128)}}
                tests["small_size"]["pass"] = all(v for k, v in tests["small_size"].items() if k.startswith("aa_"))
            else:
                tests["small_size"] = {"executed": False}
            img = P / f"final/{c}_front.png" if st != "eyes_dot" else P1 / f"final/{c}_front.png"
            tests["visual_render"] = {"executed": img.exists(), "set": "T01 sealed" if st == "eyes_dot" else "T02"}
            ran = [t for t in tests.values() if t.get("executed") and "pass" in t]
            if row["face_source"] == "missing":
                status = "missing"
            elif any(not t["pass"] for t in ran):
                status = "tested_fail"
            elif ran:
                status = "tested_pass"
            elif st == "eyes_dot":
                status = "reused"
            else:
                status = "deferred"
            row["tests"], row["status"] = tests, status
            counts[status] += 1
            inv[key] = row
    # oval (approved, Phases 1-3): not rebuilt, not re-tested here except the oval set of the final regression
    for b in BODIES:
        inv[f"eyes_oval__{b}"] = {"style": "eyes_oval", "body": b, "face_source": "approved (Phases 1-3), unchanged",
                                  "status": "reused", "tests": {"final_regression": "run_face_regression.sh all (step 10)"}}
        counts["reused"] += 1
    total = len(inv)
    out = {"phase": "04", "task": "02", "combinations": total, "counts": counts,
           "legend": {"tested_pass": "every executed automated test passed (see tests)",
                      "tested_fail": "at least one executed test failed (see tests / backlog)",
                      "reused": "evidence reused from an earlier task (face not rebuilt)",
                      "deferred": "built, no automated test output found",
                      "missing": "no T02 build record"},
           "rule": "a test counts only when its output file exists; no combination is reported as passing a test that was not run",
           "items": inv}
    (V / "coverage_inventory.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    # geometry targets (priority cases + all built)
    rows, geo = [], {}
    info = val.get("info", {})
    tcc = info.get("tri_centroid_clearance_m", {})
    for key, row in inv.items():
        if row["style"] == "eyes_oval" or "src_float_mm" not in row or row["face_source"] == "missing":
            continue
        c = row["composition"]
        cl = tcc.get(c, {})
        eye_cl = [v for n, v in cl.items() if n.startswith("eyes_")]
        g = {"limits_deg": row.get("limits_deg"), "src_float_mm": row["src_float_mm"], "rt_float_mm": row["rt_float_mm"],
             "src_ok": row["src_float_mm"] is not None and row["src_float_mm"] <= MAX_SRC * 1e3 + 1e-6,
             "rt_strict_ok": row["rt_float_mm"] is not None and row["rt_float_mm"] <= RT_STRICT * 1e3 + 1e-6,
             "rt_provisional_ok": row["rt_float_mm"] is not None and row["rt_float_mm"] <= RT_PROV * 1e3 + 1e-6,
             "min_tri_centroid_clearance_mm": round(1e3 * min(eye_cl), 3) if eye_cl else None}
        g["clearance_ok"] = None if g["min_tri_centroid_clearance_mm"] is None else g["min_tri_centroid_clearance_mm"] >= CLEAR * 1e3 - 1e-6
        geo[key] = g
    prio = ["eyes_round__sphere", "eyes_vertical_pupil__sphere", "eyes_round__bunny", "eyes_vertical_pupil__bunny",
            "eyes_round__rounded_triangle", "eyes_round__heart", "eyes_vertical_pupil__heart"]
    t1 = {k: (v.get("steps") or [{}])[-1] for k, v in rec1.items()}
    for k in prio:
        g, a = geo.get(k), t1.get(k, {})
        if not g:
            rows.append(f"{k}: sem build T02")
            continue
        rows.append("{0}: fonte {1:.2f} mm (T01 {2:.2f}) · runtime {3:.2f} mm (T01 {4:.2f}) · folga centróide {5} mm · limites {6}".format(
            k, g["src_float_mm"], 1e3 * a.get("src_float_m", float("nan")), g["rt_float_mm"],
            1e3 * a.get("rt_float_m", float("nan")),
            "—" if g["min_tri_centroid_clearance_mm"] is None else f"{g['min_tri_centroid_clearance_mm']:.3f}",
            "/".join(f"{x:g}" for x in (g["limits_deg"] or [])[:2])))
    n = len(geo)
    summ = {k: sum(1 for g in geo.values() if g[k] is True) for k in ("src_ok", "rt_strict_ok", "rt_provisional_ok", "clearance_ok")}
    rows.append("Totais ({0} combinações com build): fonte ≤ 1 mm {1}/{0} · runtime ≤ 1 mm {2}/{0} · runtime ≤ 1,5 mm {3}/{0} · folga ≥ 0,6 mm {4}/{0}".format(
        n, summ["src_ok"], summ["rt_strict_ok"], summ["rt_provisional_ok"], summ["clearance_ok"]))
    (V / "geometry_targets.json").write_text(json.dumps({"targets_mm": {"source": 1.0, "runtime_strict": 1.0,
                                                                         "runtime_provisional": 1.5, "clearance": 0.6},
                                                         "summary": summ, "n": n, "rows": rows, "items": geo},
                                                        indent=1, ensure_ascii=False), encoding="utf-8")

    # runtime metrics per style (from validate_avatar polycount + GLB bytes)
    pc, gb = info.get("polycount", {}), info.get("style_glb_bytes", {})
    met = {}
    for st in STYLES[1:]:
        tri = sorted({v for c, d in pc.items() if c.startswith(st + "__") for n, v in d.items() if n == f"{st}_left_rt"})
        src = sorted({v for c, d in pc.items() if c.startswith(st + "__") for n, v in d.items() if n == f"{st}_left"})
        sizes = [v for c, v in gb.items() if c.startswith(st + "__")]
        p_ = (rec.get(f"{st}__sphere") or rec1.get(f"{st}__sphere") or {}).get("params", {})
        layers = p_.get("layers", [])
        met[st] = {"runtime_tris_per_eye": tri, "source_tris_per_eye": src, "layers": layers,
                   "primitives_per_eye": f"{max(1, len(layers) - (1 if 'sclera_rim' in layers else 0))} (+1 on light bodies)" if "sclera_rim" in layers else max(1, len(layers)),
                   "glb_bytes_min_max": [min(sizes), max(sizes)] if sizes else None}
    (V / "runtime_metrics.json").write_text(json.dumps(met, indent=1, ensure_ascii=False), encoding="utf-8")

    # consolidation backlog (machine-readable)
    bl = []
    def add(cat, id_, desc, combos=(), src="T02", status="open"):
        bl.append({"id": id_, "category": cat, "description": desc, "combinations": sorted(combos), "origin": src, "status": status})
    for k, g in geo.items():
        if not g["src_ok"]:
            add("numerical_target_exception", f"src_float__{k}", f"flutuação da fonte {g['src_float_mm']:.2f} mm > 1 mm", [k])
        if not g["rt_provisional_ok"]:
            add("numerical_target_exception", f"rt_float__{k}", f"flutuação runtime {g['rt_float_mm']:.2f} mm > 1,5 mm (provisório)", [k])
        if g["clearance_ok"] is False:
            add("numerical_target_exception", f"clearance__{k}", f"folga de centróide {g['min_tri_centroid_clearance_mm']:.3f} mm < 0,6 mm", [k])
    for k, row in inv.items():
        for tn, t in row.get("tests", {}).items():
            if isinstance(t, dict) and t.get("executed") and t.get("pass") is False:
                cat = "renderer_dependent_issue" if tn == "small_size" else "asset_defect"
                add(cat, f"{tn}__{k}", f"{tn}: FAIL ({', '.join(t.get('failed', [])) or t.get('failures', '')})", [k])
        if row["status"] in ("deferred", "reused") and row["style"] not in ("eyes_oval",):
            miss = [tn for tn, t in row.get("tests", {}).items() if isinstance(t, dict) and not t.get("executed")]
            if miss:
                add("deferred_validation", f"deferred__{k}", "não executado na T02: " + ", ".join(miss), [k])
    for k, row in inv.items():
        if row["style"] in ("eyes_oval",):
            continue
        miss = [tn for tn in ("small_size", "face_regression_B") if not row["tests"].get(tn, {}).get("executed")]
        if miss and row["status"] in ("tested_pass", "tested_fail"):
            add("deferred_validation", f"deferred_visual__{k}", "amostra representativa: " + ", ".join(miss) + " não executados", [k])
    add("artistic_adjustment", "half_blink_natural_lid", "meio-piscar 'pálpebra' (corte reto) inviável sem morph intermediário; entregue squash λ por corpo — decisão do Breno", src="T02", status="pending_decision")
    add("artistic_adjustment", "ringed_highlight", "brilho interno do Ringed (ícone ref_03) não modelado — decisão do Breno", src="T02", status="pending_decision")
    add("artistic_adjustment", "light_body_rim", "faixa de borda #D0D0CC em corpos claros (3 primitivas nesses corpos) — aprovação do Breno", src="T02", status="pending_decision")
    for it in (J(P1 / "validation/validation_eye_styles.json") or {}).get("summary", {}).get("failed", []):
        pass  # T01 failures are re-evaluated by the T02 validation of the same combinations (not copied)
    (V / "consolidation_backlog.json").write_text(json.dumps({"categories": ["artistic_adjustment", "asset_defect",
                                                                            "numerical_target_exception", "renderer_dependent_issue",
                                                                            "deferred_validation"],
                                                             "count": len(bl), "items": bl}, indent=1, ensure_ascii=False),
                                                  encoding="utf-8")
    vs = val.get("summary", {})
    txt = [f"Cobertura: {total} combinações (11 corpos × 8 estilos) · testadas PASS {counts['tested_pass']} · com falha {counts['tested_fail']} · reaproveitadas {counts['reused']} · adiadas {counts['deferred']} · sem build {counts['missing']}",
           f"validate_avatar (estilos): {vs.get('passed', '—')}/{vs.get('total', '—')} checks",
           rows[-1], f"Backlog de consolidação: {len(bl)} itens (consolidation_backlog.json)", "Nada aprovado visualmente sem o Breno."]
    (V / "compact_summary.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    print("INVENTORY", json.dumps(counts), "backlog", len(bl))


if __name__ == "__main__":
    main()
