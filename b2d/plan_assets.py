"""Derive asset prefixes from the three pinned scenes and shared generalization config."""
import argparse,json,re
from pathlib import Path
from b2d.fetch import TASKS,write_json


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True,help='Previously probed inventory (no asset transfer)');a=p.parse_args()
 root=a.root.resolve();up=root/'Bench2Dex';inventory=json.loads(a.inventory.read_text())
 texts='\n'.join((up/'scenes'/f'{scene}.yaml').read_text() for scene,_,_ in TASKS.values())+'\n'+(up/'configs/scene/generalization.yaml').read_text()
 prefixes=set(re.findall(r'dex2bench_dataset/(Objects/[^/\s]+)',texts))
 prefixes.update(['Robots_p/ur5+RH56DFX','Robots_p/ur5+wuji','Robots_p/ur5+RH5DG2','Background','scenes','textures'])
 rows=[r for r in inventory['files'] if r[2]=='dex2bench_dataset' and any(r[3].startswith(pre+'/') for pre in prefixes)]
 if not rows:raise ValueError('Inventory contains no selected assets')
 out=root/'selection_assets_three_tasks.json'
 plan={'revisions':{'Bench2Dex/Assets':inventory['revisions']['Bench2Dex/Assets']},'files':rows,'prefixes':sorted(prefixes),'scope':'three scene object sets, configured clutter, all configured shared randomization and three robot families'}
 if out.exists() and json.loads(out.read_text())['files']!=rows:raise RuntimeError('Selection changed; preserve the old manifest and review upstream version before replacing it')
 write_json(out,plan);print(f'{out}: {len(rows)} files, {sum(r[4] for r in rows)/1e9:.3f} GB')
if __name__=='__main__':main()
