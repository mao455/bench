"""Local segment links, backed by existing videos or explicitly missing media."""
import html,os,json
from b2d.lab.core import LAB,read,write
from .state import SP

def main():
 dest=SP/'segment_review';dest.mkdir(exist_ok=True);cardmap={};video_map={}
 for study in LAB.joinpath('studies').iterdir():
  for p in (study/'cards').glob('*.json'):
   try:
    c=read(p)
    for ep in c.get('episodes',[]):cardmap[(c.get('run_id'),ep)]=(study.name,c.get('id',p.stem))
   except (ValueError,KeyError):pass
 for (run,ep),(study,cid) in cardmap.items():
  candidates=list((LAB/'studies'/study/'videos').glob(f'{cid}_{ep}_*.mp4'))
  if candidates:video_map[(run,ep)]=candidates[0]
 if (SP/'archive_videos/index.json').exists():
  for r in read(SP/'archive_videos/index.json'):video_map[(r['run'],r['episode'])]=SP/r['file']
 index=[]
 for p in sorted((SP/'event_ledgers').glob('*.json')):
  data=read(p);run=data['run'];ep=data['layout'];video=video_map.get((run,ep));name=p.stem+'.html';card=cardmap.get((run,ep),('unknown','unknown'))[1]
  text=['<!doctype html><meta charset="utf-8"><style>body{font:14px sans-serif;max-width:1250px;margin:auto}video{width:100%;position:sticky;top:0;max-height:48vh;background:black}td,th{padding:5px;border-bottom:1px solid #ddd;text-align:left}pre{white-space:pre-wrap}</style>',f'<h1>{html.escape(card)} / {ep}: 物理子段</h1><p>子段不增加尝试次数。接触、意图和失持原因未由几何推断为事实。原始完整数据仅本机。</p>']
  if video:text.append(f'<video controls preload="metadata" src="{html.escape(os.path.relpath(video,dest))}"></video><script>function play(a,b){{let v=document.querySelector("video");v.currentTime=a/20;v.play();v.ontimeupdate=()=>{{if(v.currentTime>=b/20)v.pause()}}}}</script>')
  else:text.append('<p>该记录尚无导出视频；下表保留原HDF与拍号定位，不声称此处能够播放。</p>')
  text.append('<table><tr><th>拍号</th><th>对象/物理进入</th><th>实测运动筛查</th><th>控制来源</th><th>后继与副作用</th></tr>')
  for k,r in enumerate(data['rows']):
   a,b=r['start_tick'],r['end_tick_exclusive'];play=f'<button onclick="play({a},{b})">播放 {a}–{b-1}</button>' if video else f'{a}–{b-1}';actor=r['controller_source']['actor'];effects=r['side_effects'];detail=dict(entry_state=r['entry_state'],prediction=r['prediction'],command_motion=r['command_motion'],object_change=r['object_change'],side_effects=effects,successor_entry=r['successor_entry'],controller_source=r['controller_source'],evidence_classes=r['evidence_classes'])
   text.append(f'<tr id="segment-{k}"><td>{play}</td><td>{r["object_index"]+1} / {r["physical_entry"]}<br>{html.escape(r["entry_countability"])}</td><td>{html.escape(r["kinematic_phase"])}</td><td>{html.escape(str(actor))}</td><td>余{r["successor_entry"]["remaining_ticks"]}拍；箱平移{effects["box_horizontal_max_m"]*1000:.1f}mm；关节超限{effects["joint_peak_excess_rad"]:.5f}rad<details><summary>可定位证据</summary><pre>{html.escape(json.dumps(detail,ensure_ascii=False,indent=2))}</pre></details></td></tr>')
  text.append('</table>');(dest/name).write_text('\n'.join(text));index.append(dict(card=card,run=run,episode=ep,page=name,video_available=bool(video),segments=len(data['rows'])))
 (dest/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>attempt27 本机物理子段账</h1><p>版本、重复布局和未知保留。表中的运动类别是筛查，不能替代原生接触。</p>'+'\n'.join(f'<p><a href="{r["page"]}">{r["card"]} / {r["episode"]}</a>：{r["segments"]}子段，{"视频可定位" if r["video_available"] else "仅原记录定位"}</p>' for r in index));write(SP/'segment_viewer_inventory.json',dict(records=len(index),with_video=sum(r['video_available'] for r in index),rows=index));print('segment viewers',len(index),'existing videos',sum(r['video_available'] for r in index))
 root=SP/'review.html';s=root.read_text();link='<p><a href="segment_review/index.html">逐段证据、控制来源和后继状态</a></p>'
 if 'segment_review/index.html' not in s:root.write_text(s+link)
if __name__=='__main__':main()
