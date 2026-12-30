"""Run the original Q# Bell and GHZ operations in an isolated local simulator."""
import json
import math
from importlib.metadata import version
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import qsharp

if version("qsharp") != "1.26.0":
    raise SystemExit("Pinned Q# simulator required")
root=Path(__file__).resolve().parents[1]
expected=[1/math.sqrt(2)]*3+[-1/math.sqrt(2)]
results=[]
with tempfile.TemporaryDirectory(prefix="fermion-bell-preview-") as path:
    project=Path(path)
    (project/"src").mkdir()
    (project/"qsharp.json").write_text("{}\n")
    for name in ["src/Core/StatePrep.qs","src/Characterization/BellWitness.qs"]:
        shutil.copyfile(root/name,project/"src"/Path(name).name)
    qsharp.init(project_root=str(project))
    for shots in (256,1024,4096):
        s,*corr=qsharp.eval(f"Fermion.Characterization.RunCHSHInequalityTest({shots})")
        # Conservative Hoeffding envelope across the finite 12 sampled correlations.
        radius=math.sqrt(2*math.log(24/1e-8)/shots)
        if len(corr)!=4 or abs(s-(sum(corr[:3])-corr[3]))>1e-12:
            raise SystemExit("Native correlation summary inconsistent")
        counts=[]
        for actual,theory in zip(corr,expected):
            plus=round((actual+1)*shots/2)
            if not math.isfinite(actual) or not 0<=plus<=shots or actual!=(2*plus-shots)/shots:
                raise SystemExit("Correlation inconsistent with integer shot count")
            if abs(actual-theory)>radius:
                raise SystemExit("Native Bell sample outside conservative theory envelope")
            counts.append({"same":plus,"different":shots-plus,"correlation":actual,"theory":theory})
        results.append({"shots":shots,"s":s,"radius":radius,"counts":counts})
    ghz=qsharp.eval("Fermion.Characterization.EvaluateGHZWitness(1)")
    if ghz != -0.5:
        raise SystemExit("Native GHZ inversion fixture disagrees with exact ideal state")
Path(sys.argv[1]).write_text(json.dumps({"source":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
    "runtime":version("qsharp"),"theoryS":2*math.sqrt(2),"ghzWitness":ghz,"cases":results},indent=2,allow_nan=False)+"\n")
print("Native Q# Bell: 3 shot budgets, 12 native correlations, exact count identity and GHZ inversion verified.")
