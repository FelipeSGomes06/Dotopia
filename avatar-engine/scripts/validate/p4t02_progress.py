"""Phase 4 · T02 — persistent recovery checkpoint (stdlib only; system Python or Blender's).

Rebuilds, from DISK STATE only (never from conversation memory):
  reports/phase-04/task-02-state.json   machine-readable execution state manifest
  reports/phase-04/task-02-progress.md  human recovery file (PT-BR)
Inputs: previews/phase-04-task-02/eye_styles.json (build records), source/faces/styles/*.blend (mtime >= task start),
logs/retry_queue.json (failed builds), logs/stage_times.csv, deliverable files, and the hand-kept notes
reports/phase-04/task-02-progress-notes.json (active stage, iterations, blockers, next command).
Run after every build (avatar_components.py calls it through env DOTOPIA_PROGRESS_CMD) and every batch.
    C:/Python314/python.exe scripts/validate/p4t02_progress.py
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PV = ROOT / "previews/phase-04-task-02"
EX = ROOT / "exports/experimental/phase-04-task-02"
RV = ROOT / "review-package/phase-04/task-02"
REP = ROOT / "reports/phase-04"
NOTES = REP / "task-02-progress-notes.json"
TASK_START = time.mktime(time.strptime("2026-12-11 17:51:57", "%Y-%m-%d %H:%M:%S"))
BODIES = ["sphere", "frog", "heart", "rounded_triangle", "butterfly", "bunny", "capsule", "flower", "rosette",
          "rounded_polygon", "rounded_diamond"]
REPRESENTATIVE = BODIES[:5]
STYLES = ["round", "vertical_pupil", "dot", "winged", "starry", "ringed", "half_lidded"]
NEW = {"winged", "starry", "ringed", "half_lidded"}
SRC_MAX, RT_STRICT, RT_PROV = 0.0010, 0.0010, 0.0015


def _j(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def combos():
    rec = _j(PV / "eye_styles.json", {})
    q = _j(PV / "logs/retry_queue.json", {})
    notes = _j(NOTES, {})
    flags = notes.get("combo_flags", {})
    out = []
    for b in BODIES:
        for s in STYLES:
            k = f"eyes_{s}__{b}"
            r = rec.get(k)
            blend = ROOT / f"source/faces/styles/{k}.blend"
            fresh = blend.exists() and blend.stat().st_mtime >= TASK_START
            fail = q.get(k) if q.get(k) and not q[k].get("resolved") else None
            if s == "dot":
                st = "reused_t01" if r and blend.exists() else "missing"
            elif fail:
                st = "failed"
            elif r and fresh:
                st = "built"
            elif r and s in ("round", "vertical_pupil"):
                st = "stale_t01"          # T01 face: must be rebuilt with the T02 two-tone fix
            else:
                st = "pending"
            m = {}
            if r:
                last = r["steps"][-1]
                m = {"limits_deg": r["limits_deg"][:2], "src_mm": round(last["src_float_m"] * 1e3, 3),
                     "rt_mm": round(last["rt_float_m"] * 1e3, 3)}
                m["src_ok"] = last["src_float_m"] <= SRC_MAX + 1e-6
                m["rt_class"] = ("strict" if last["rt_float_m"] <= RT_STRICT + 1e-6 else
                                 "provisional" if last["rt_float_m"] <= RT_PROV + 1e-6 else "exception")
            fl = flags.get(k)
            out.append({"key": k, "body": b, "style": s, "status": st, "representative": b in REPRESENTATIVE,
                        "face_file": str(blend.relative_to(ROOT)).replace("\\", "/") if blend.exists() else None,
                        **m, **({"flag": fl} if fl else {}),
                        **({"failure": {"error": fail["error"][:300], "attempts": fail.get("attempts"),
                                        "time": fail.get("time")}} if fail else {})})
    return out


def deliverables():
    def cnt(d, pat):
        d = Path(d)
        return len(list(d.glob(pat))) if d.exists() else 0
    comps = [l.strip() for l in (ROOT / "scripts/render/style_comps_t02.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    have = sum((ROOT / f"source/composites/{c}.blend").exists() for c in comps)
    zips = ROOT / "review-package/zips"
    return {
        "compositions_t02_list": f"{have}/{len(comps)}",
        "glb_files": cnt(EX, "**/*.glb"),
        "validation_json": cnt(PV / "validation", "*.json"),
        "face_regression_results": cnt(PV / "face_regression", "**/*.json"),
        "small_size_results": cnt(PV / "small_size_mask", "**/*.json"),
        "renders_png": cnt(PV / "renders", "**/*.png"),
        "videos": cnt(PV / "videos", "**/*.mp4"),
        "sheets": cnt(PV / "sheets", "*.*"),
        "report": (REP / "task-02-report.md").exists(),
        "review_package_files": cnt(RV, "**/*.*"),
        "canonical_zip": (zips / "DOTOPIA-Phase04-Task02-Review.zip").exists(),
        "zip_parts": cnt(zips / "mobile", "DOTOPIA-Phase04-Task02-Part*.zip"),
        "sealed": (PV / "SEALED.json").exists(),
    }


def stages():
    p = PV / "logs/stage_times.csv"
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    C = combos()
    notes = _j(NOTES, {})
    by = {}
    for c in C:
        by.setdefault(c["status"], []).append(c["key"])
    new = [c for c in C if c["style"] in NEW]
    state = {
        "task": "phase-04/task-02", "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "counts": {k: len(v) for k, v in sorted(by.items())},
        "new_styles_built": f"{sum(c['status'] == 'built' for c in new)}/{len(new)}",
        "round_vp_rebuilt": f"{sum(c['status'] == 'built' for c in C if c['style'] in ('round', 'vertical_pupil'))}/22",
        "active_stage": notes.get("active_stage"), "next_action": notes.get("next_action"),
        "next_command": notes.get("next_command"), "iterations": notes.get("iterations", {}),
        "blockers": notes.get("blockers", []), "decisions": notes.get("decisions", []),
        "deliverables": deliverables(), "stages": stages(), "combinations": C,
    }
    REP.mkdir(parents=True, exist_ok=True)
    (REP / "task-02-state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
    L = [f"# DOTOPIA · Fase 4 · T02 — progresso e recuperação",
         "",
         f"Gerado automaticamente por `scripts/validate/p4t02_progress.py` em {state['generated']} (estado lido do disco).",
         "Manifesto de máquina: `reports/phase-04/task-02-state.json`. Notas manuais: `reports/phase-04/task-02-progress-notes.json`.",
         "",
         "## Estado",
         f"- Etapa ativa: **{state['active_stage'] or '—'}**",
         f"- Estilos novos construídos: **{state['new_styles_built']}** · Round/VP reconstruídos: **{state['round_vp_rebuilt']}**",
         "- Contagem: " + ", ".join(f"{k} {v}" for k, v in state["counts"].items()),
         f"- Próxima ação: {state['next_action'] or '—'}",
         f"- Comando: `{state['next_command'] or '—'}`",
         "",
         "## Bloqueios e dependências"]
    L += [f"- {b}" for b in state["blockers"]] or ["- nenhum registrado"]
    L += ["", "## Iterações"]
    L += [f"- {k}: {v}" for k, v in state["iterations"].items()] or ["- —"]
    L += ["", "## Combinações (flutuação em mm; meta fonte ≤ 1, runtime ≤ 1 estrito / ≤ 1,5 provisório)", "",
          "| combinação | estado | limites | fonte | runtime | classe | obs. |", "|---|---|---|---|---|---|---|"]
    for c in C:
        L.append(f"| {c['style']} × {c['body']} | {c['status']} | {c.get('limits_deg', '')} | {c.get('src_mm', '')} | "
                 f"{c.get('rt_mm', '')} | {c.get('rt_class', '')}{'' if c.get('src_ok', True) else ' · fonte > 1'} | "
                 f"{c.get('flag', '') or (c['failure']['error'][:80] if c.get('failure') else '')} |")
    L += ["", "## Entregáveis"] + [f"- {k}: {v}" for k, v in state["deliverables"].items()]
    L += ["", "## Restante"] + [f"- {x}" for x in notes.get("remaining", [])]
    L += ["", "## Tempos por etapa", "", "| id | etapa | início | fim | s | resultado |", "|---|---|---|---|---|---|"]
    L += [f"| {s.get('id')} | {s.get('stage')} | {s.get('start')} | {s.get('end')} | {s.get('seconds')} | {s.get('result')} |"
          for s in state["stages"]]
    (REP / "task-02-progress.md").write_text("\r\n".join(L) + "\r\n", encoding="utf-8", newline="")
    print("P4T02_PROGRESS", json.dumps(state["counts"]), state["new_styles_built"], state["round_vp_rebuilt"])


if __name__ == "__main__":
    main()
