import sys, json, bpy, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/lib"))
import dotopia
from dotopia import bodies, facefit, gazepose
comp=sys.argv[sys.argv.index("--")+1]; key=sys.argv[sys.argv.index("--")+2]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/f"source/composites/{comp}.blend"))
f=bodies.field(key)
def lv(o,k=None):
    me=o.data; co=np.empty(len(me.vertices)*3); (me.shape_keys.key_blocks[k].data if k else me.vertices).foreach_get("co",co); return co.reshape(-1,3)
for side in ("left","right"):
    o=bpy.data.objects[f"eyes_oval_{side}"]
    tab=gazepose.table_from_obj(o)
    Wc=np.asarray(json.loads(o["gaze_corrective"])["weights"])
    names=facefit.corr_names(Wc.shape[2])+facefit.corr_names(Wc.shape[2],True)
    ck={nm:lv(o,nm) for nm in names}
    v,bl,hd=lv(o),lv(o,"blink"),lv(o,"hide")
    bb=(lv(o,"blink_bulge")-v) if "blink_bulge" in o.data.shape_keys.key_blocks else 0
    states={"rest":v,"blink":bl,"hidden":bl+hd-v,"half":0.5*(v+bl)+bb}
    coup={"rest":{},"blink":{"blink":1.0},"hidden":{"blink":1.0},"half":{"blink":0.5}}
    def at(P,tr,st): return P+sum((w*(ck[nm]-v) for nm,w in facefit.coupled(tr[2],coup[st]).items()),np.zeros_like(v))
    for label,T in (("nodes+half(2-corner diag)",facefit.table_states(tab,Wc)),("bilinear sub4",facefit.table_states(tab,Wc,sub=4)),("bilinear sub8",facefit.table_states(tab,Wc,sub=8))):
        best=(1,None,None)
        for st,P in states.items():
            for i,tr in enumerate(T):
                d=float(f(at(P,tr,st)@np.asarray(tr[0]).T+np.asarray(tr[1])).min())
                if d<best[0]: best=(d,st,i)
        print("PROBE",side,label,len(T),round(best[0]*1000,4),"mm",best[1],best[2])
