"""Export and fully decode local original candidate/reference/failure videos."""
import sys,html,cv2
from b2d.lab.core import LAB,read,write,sha,lines
from b2d.video import convert
from .state import SP

def main(ids):
 dest=SP/'videos';dest.mkdir(exist_ok=True);scores={r['card_id']:r for r in lines(SP/'results.jsonl')};rows=read(dest/'index.json') if (dest/'index.json').exists() else [];by={r['card']:r for r in rows}
 for cid in ids:
  c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];source=next((run/'recordings').rglob('*.hdf5'));target=dest/f"{cid}_{c['episodes'][0]}_{__import__('pathlib').Path(c['candidate']).name}.mp4"
  if not target.exists():convert(source,target)
  cap=cv2.VideoCapture(str(target));count=0
  while cap.read()[0]:count+=1
  cap.release()
  import h5py
  with h5py.File(source) as f:expected=len(f['robot/qpos'])
  assert count==expected,(cid,count,expected)
  by[cid]=dict(card=cid,layout=c['episodes'][0],run=run.name,file=target.name,decoded_frames=count,source_sha256=sha(source),mp4_sha256=sha(target),score=scores[cid],evidence='original recorded RGB only; no resimulation or upload');print(cid,count,flush=True)
 rows=list(by.values());write(dest/'index.json',rows)
 text=['<!doctype html><meta charset="utf-8"><title>attempt27 对照与失败</title><style>body{font:16px sans-serif;max-width:1100px;margin:30px auto}video{width:100%}</style><h1>原执行：候选、对照与失败</h1><p>本机资料。原生、严格、关节合规分别看；前缀失配仅作布局比较。</p>']
 for row in rows:
  s=row['score'];text.append(f'<h2>{html.escape(row["card"])} / {s["version"]} / {row["layout"]}</h2><video controls preload="metadata" src="{row["file"]}"></video><p>末态按序稳定级数{s["retained_stages"]}（不是末帧几何球数）；Q1={s["Q1"]}，M={s["M"]}，Jfull={s["Jfull"]}；完整解码{row["decoded_frames"]}帧。</p>')
 (dest/'index.html').write_text('\n'.join(text));(SP/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>attempt27 本机证据</title><h1>attempt27 本机证据</h1><p><a href="media/index.html">C035原片与三段带拍号片段</a></p><p><a href="videos/index.html">新候选、冻结对照和失败反例</a></p>')
if __name__=='__main__':main(sys.argv[1:])
