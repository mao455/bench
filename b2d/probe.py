"""Supervised unloaded four-group native robot diagnostic, independent of benchmark scores."""
import argparse,json,subprocess,time,uuid
from pathlib import Path
from b2d.launch import PROJECT,stop
from b2d.fetch import write_json,TASKS


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--task',choices=TASKS,required=True);p.add_argument('--timeout',type=float,default=240);a=p.parse_args()
 root=PROJECT/'runs'/f'robot{a.task}_probe_{time.strftime("%Y%m%d_%H%M%S")}_{uuid.uuid4().hex[:6]}'
 log=root.with_suffix('.log');child=None
 cmd=[str(PROJECT/'.envs/sim/bin/python'),str(PROJECT/'scripts/probe_robot.py'),'--headless','--task',a.task,'--output',str(root)]
 print(root,flush=True)
 try:
  with log.open('w') as stream:
   child=subprocess.Popen(cmd,cwd=PROJECT,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
   child.wait(timeout=a.timeout)
  status=json.loads((root/'status.json').read_text())
  if child.returncode or status['state']!='passed':raise RuntimeError(f'Robot diagnostic failed; see {log}')
  import imageio.v2 as imageio
  reader=imageio.get_reader(str(root/'unloaded_probe.mp4'));frames=sum(1 for _ in reader);reader.close()
  if frames!=160:raise RuntimeError(f'Incomplete video: {frames}/160 frames')
  write_json(root/'video_validation.json',{'playable':True,'frames':frames,'fps':20,'duration_s':8,'evidence':'unloaded diagnostic, not task rollout'})
  print(f'PASSED {root}',flush=True)
 finally:stop(child)
if __name__=='__main__':main()
