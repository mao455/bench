"""Capture reproducible environment, assets and run status without reading credentials."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from b2d.fetch import write_json
from b2d.launch import PROJECT

PACKAGES=['isaacsim','isaaclab','torch','torchvision','numpy','h5py','Flask','huggingface-hub','hydra-core','diffusers','dill','wandb','zarr','numcodecs']


def run(command,cwd=None):
    p=subprocess.run(command,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    return {'returncode':p.returncode,'output':p.stdout}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=PROJECT/'runs/doctor.json');a=p.parse_args()
    report={'project':str(PROJECT),'system':platform.platform(),'disk_free_bytes':shutil.disk_usage(PROJECT).free,'environments':{}}
    code="import json,sys,importlib.metadata as m; result={'python':sys.version,'executable':sys.executable,'packages':{}}\nfor p in "+repr(PACKAGES)+":\n try: result['packages'][p]=m.version(p)\n except m.PackageNotFoundError: pass\nprint(json.dumps(result))"
    for name,path in [('tools',PROJECT/'.venv/bin/python'),('simulation',PROJECT/'.envs/sim/bin/python'),('policy',PROJECT/'.envs/policy/bin/python')]:
        if path.exists():
            report['environments'][name]=run([str(path),'-c',code])
            report['environments'][name]['pip_check']=run([str(path),'-m','pip','check'])
    for name in ['Bench2Dex','IsaacLab']:
        root=PROJECT/'data'/name
        report[name]={'sha':run(['git','rev-parse','HEAD'],root),'status':run(['git','status','--short'],root)}
    report['gpu']=run(['nvidia-smi'])
    pin=PROJECT/'data/bench2dex_revisions.json'
    if pin.exists():report['revisions']=json.loads(pin.read_text())
    report['selections']={}
    for path in (PROJECT/'data').glob('selection*.json'):
        if path.name.endswith('.mirror.json'):continue
        d=json.loads(path.read_text());rows=d['files'];missing=[];present=0
        for row in rows:
            f=PROJECT/'data'/row[2]/row[3]
            if not f.exists() or f.stat().st_size!=row[4]:missing.append(row[3])
            else:present+=row[4]
        report['selections'][path.name]={'files':len(rows),'expected_bytes':sum(r[4] for r in rows),'present_bytes':present,'missing_files':len(missing),'first_missing':missing[:10]}
    write_json(a.output,report);print(a.output)
if __name__=='__main__':main()
