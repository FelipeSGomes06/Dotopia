"""Facial expression contract (Phase 2 · T02): morph targets, expression states and transitions.

No feature is hidden by pushing it below the body surface (T01 'tuck'/'hidden' removed). Every morph
target is conformed ON the offset surface (eye lift / stroke lift), and visibility changes only happen
where two features coincide:

  eyes   : blink (squash to the closed line), hide (closed line -> zero height, same place)
  stroke : relax_line   (relaxed arc -> exactly over the eye's closed line, slightly larger: covers it)
           relax_mid    (conformed in-between arc: the arc->line path never cuts below the surface)
           relax_vanish (closed line -> zero width; delta-encoded: active together with relax_line)

relax_in : eye blinks shut -> stroke appears ON the closed eye line (vanish 1->0, coincident) -> eye
           collapses under it (hide 0->1) -> line grows through the in-between into the relaxed arc.
relax_out: exact time reversal.
Linear morph blending (glTF) only ever interpolates between neighbouring conformed shapes.
"""
from __future__ import annotations

EYE_MORPHS = ["blink", "hide"]
STROKE_MORPHS = ["relax_mid", "relax_line", "relax_vanish"]
EXPR_STATE = {
    "expr_neutral": {"blink": 0.0, "hide": 0.0, "relax_mid": 0.0, "relax_line": 1.0, "relax_vanish": 1.0},
    "expr_blink": {"blink": 1.0, "hide": 0.0, "relax_mid": 0.0, "relax_line": 1.0, "relax_vanish": 1.0},
    "expr_relaxed_closed": {"blink": 1.0, "hide": 1.0, "relax_mid": 0.0, "relax_line": 0.0, "relax_vanish": 0.0},
}
RELAX_LEN = 21  # frames at 30 fps (0.7 s); timing = original interpretation
RELAX_IN = {
    "blink": [(0, 0.0), (5, 1.0)],
    "relax_vanish": [(0, 1.0), (5, 1.0), (7, 0.0)],
    "hide": [(0, 0.0), (7, 0.0), (9, 1.0)],
    "relax_line": [(0, 1.0), (9, 1.0), (15, 0.0)],
    "relax_mid": [(0, 0.0), (9, 0.0), (15, 1.0), (21, 0.0)],
}
RELAX_OUT = {k: [(RELAX_LEN - f, v) for f, v in reversed(c)] for k, c in RELAX_IN.items()}
LINE_COVER = 1.06   # closed-line stroke is 6 % larger than the eye's closed line (covers it while it collapses)


def contract() -> dict:
    return {"morphs": {"eyes": EYE_MORPHS, "stroke": STROKE_MORPHS}, "states": EXPR_STATE,
            "transitions": {"relax_in": {k: [list(x) for x in v] for k, v in RELAX_IN.items()},
                            "relax_out": {k: [list(x) for x in v] for k, v in RELAX_OUT.items()},
                            "length_frames": RELAX_LEN, "fps": 30},
            "rules": ["morph targets stay on the offset surface (never below the body)",
                      "visibility changes only where features coincide (closed-eye line)",
                      "weights are linear (glTF); relax_mid keeps the arc->line path above the surface"]}
