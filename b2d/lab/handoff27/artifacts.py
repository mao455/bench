"""Local aligned traces and videos; raw media never enters public publication."""
import csv,json,html,subprocess
import cv2,h5py,numpy as np,matplotlib,imageio_ffmpeg
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from b2d.lab.core import PROJECT,LAB,read,write,lines,sha
from b2d.lab.reach27.geometry import events
from .audit import SP,OLD
from b2d.lab.attempt27.signals import RADII


def timeline(r):
    if 'joint60_data' not in r:return None
    key=f'{r["study"]}_{r["card"]}'
    if (SP/'timelines'/f'{key}.png').exists() and (SP/'timelines'/f'{key}.csv').exists():return key
    x=dict(np.load(OLD/'signals'/f'{r["run"]}_{r["layout"]}.npz'));s=dict(np.load(SP/'series'/f'{key}.npz'));m=read(OLD/'signals'/f'{r["run"]}_{r["layout"]}.json');x['gap']=x['gap']-(RADII-np.asarray(m['radii_m']))[None,:,None];names=m['names'];n=r['n'];t=np.arange(n);plane=r['offline_table_height_base_m'];run=LAB/'runs'/r['run'];layerfile=run/'audit/attempt27_layers.jsonl';layers={e['tick']:e for e in lines(layerfile)} if layerfile.exists() else {};ev=events(run,r['layout']);per={}
    for e in ev:per.setdefault(e.get('tick'),[]).append(e)
    first=r['joint60_data']['first_formal'];joint=first['joint'] if first else names[0];j=names.index(joint);mode='unknown';records=[]
    for k in range(n):
        es=per.get(k,[])
        for e in es:
            if e.get('mode'):mode=e['mode']
        layer=layers.get(k,{});values={v['layer']:v['command'][j] for v in layer.get('layers',[]) if 'command' in v};age=[e.get('observation_age_ticks',e.get('plane_age_ticks',e.get('age_ticks'))) for e in es if any(v in e for v in ['observation_age_ticks','plane_age_ticks','age_ticks'])];post=s['q60'][3*k:min(3*k+3,len(s['q60']))];ex=s['ex60'][3*k:min(3*k+3,len(s['ex60']))]
        records.append(dict(tick=k,seconds=k/20,physics_steps=f'{3*k}:{min(3*k+3,len(s["q60"]))}',mode=mode,first_joint=joint,preaction_q_rad=float(x['q'][k,j]),issued_rad=float(x['a'][k,j]),measured_poststep_rad=json.dumps(post[:,j].tolist()),maximum_poststep_excess_rad=None if not len(ex) else float(ex.max()),ACT_aggregated_unclipped_joint=None if layer.get('ACT_output_named') is None else layer['ACT_output_named'][j],clipped_proposal_joint=None if layer.get('clipped_proposal') is None else layer['clipped_proposal'][j],layer_joint_values=json.dumps(values),right_finger_table_clearance_mm=float((x['finger_min'][k,0,2]-plane)*1000),left_finger_table_clearance_mm=float((x['finger_min'][k,1,2]-plane)*1000),golf_right_gap_mm=float(x['gap'][k,1,0]*1000),golf_left_gap_mm=float(x['gap'][k,1,1]*1000),golf_center_m=json.dumps(x['C'][k,1].tolist()),golf_relative_right_palm_m=json.dumps((x['C'][k,1]-x['palm'][k,0,:3,3]).tolist()),golf_speed_m_s=float(s['speed'][k,1]),first_ball_inside=bool(s['inside'][k,0]),second_condition=bool(s['good'][k,1]),observation_age_ticks=json.dumps(age),following_error_before_command_max_rad=float(abs(x['q'][k]-x['a'][max(0,k-1)]).max()),events=json.dumps([e['skill_event'] for e in es])))
    file=SP/'timelines'/f'{key}.csv'
    with file.open('w') as f:w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    fig,ax=plt.subplots(5,1,figsize=(13,12),sharex=True);phys=(s['physics_steps']+1)/3
    ax[0].plot(phys,s['ex60'].max(1));ax[0].axhline(.0001,c='red',ls='--');ax[0].axhline(.005,c='orange',ls='--');ax[0].set_yscale('symlog',linthresh=.0001);ax[0].set_ylabel('60Hz excess / rad')
    ax[1].plot(phys,s['q60'][:,j],label='measured poststep');ax[1].step(t,x['a'][:,j],where='post',label='issued at tick');ax[1].set_ylabel(joint);ax[1].legend()
    for i in range(4):ax[2].plot(t,x['C'][:,i,2]-x['C'][0,i,2],label=f'ball{i+1} dz')
    ax[2].set_ylabel('object dz / m');ax[2].legend(ncol=4)
    for i,side in enumerate(['right','left']):ax[3].plot(t,(x['finger_min'][:,i,2]-plane)*1000,label=f'{side} table clearance');ax[4].plot(t,x['gap'][:,1,i]*1000,label=f'golf {side} gap')
    ax[3].axhline(0,c='black',lw=.5);ax[3].set_ylabel('nominal mm');ax[3].legend();ax[4].set_ylabel('nominal mm');ax[4].legend();ax[4].set_xlabel('20Hz tick; poststep physical s plotted at (s+1)/3; exposure timestamps unknown')
    for a in ax:
        a.grid(alpha=.2)
        for i,k in enumerate(r['confirmations']):
            if k is not None:a.axvline(k,color=f'C{i}',alpha=.35)
        if first:a.axvline((first['physics_step']+1)/3,c='red',ls=':')
    fig.suptitle(f'{r["card"]} layout {r["layout"]}: original q/issued commands and independent object conditions; no contact-force inference');fig.tight_layout();fig.savefig(SP/'timelines'/f'{key}.png',dpi=110);plt.close(fig)
    return key


def video(r,start,end,label):
    run=LAB/'runs'/r['run'];out=SP/'media'/f'{r["card"]}_{label}_{start}_{end}.mp4';frames=[];dest=SP/'media'/f'{r["card"]}_{label}_sheet.jpg';samples=list(np.linspace(start,end-1,6,dtype=int))
    if out.exists() and dest.exists():return dict(card=r['card'],start=start,end=end,path=str(out.relative_to(SP)),sheet=str(dest.relative_to(SP)),source_recording=r['recording'],frame_rate=20)
    sheet=np.zeros((6*210,960,3),np.uint8)
    with h5py.File(next((run/'recordings').rglob(f'episode_{r["layout"]:06d}.hdf5'))) as f:
        pipe=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','960x260','-r','20','-i','-','-an','-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
        try:
            for t in range(start,min(end,len(f['robot/qpos']))):
                canvas=np.zeros((260,960,3),np.uint8)
                for j,cam in enumerate(['cam_overhead','cam_stereo_left','cam_wrist_right']):
                    image=cv2.imdecode(f[f'cameras/{cam}/rgb'][t],cv2.IMREAD_COLOR);image=cv2.resize(image,(320,240));canvas[20:,j*320:(j+1)*320]=image
                cv2.putText(canvas,f'{r["card"]} | layout {r["layout"]} | policy tick {t} | before physics {3*t} | {t/20:.2f}s',(8,15),cv2.FONT_HERSHEY_SIMPLEX,.42,(255,255,255),1);pipe.stdin.write(canvas.tobytes())
                if t in samples:
                    i=samples.index(t);small=cv2.resize(canvas,(960,210));sheet[i*210:(i+1)*210]=small
        finally:pipe.stdin.close()
        if pipe.wait()!=0:raise RuntimeError('ffmpeg failed')
    cv2.imwrite(str(dest),sheet)
    return dict(card=r['card'],start=start,end=end,path=str(out.relative_to(SP)),sheet=str(dest.relative_to(SP)),source_recording=r['recording'],frame_rate=20)


def main():
    for name in ['timelines','media']: (SP/name).mkdir(exist_ok=True)
    rows=read(SP/'records.json');lookup={r['card']:r for r in rows};items=[]
    for r in rows:
        key=timeline(r);items.append((r,key));print('timeline',r['card'],flush=True)
    clips=[]
    for c,a,b,label in [('A022',380,540,'golf_joint'),('C035',395,515,'golf_joint'),('C036',400,510,'slip'),('A041',400,750,'empty_handoff_box'),('A069',1160,1190,'retention'),('A020',516,660,'soccer_success'),('A014',679,850,'soccer_failure')]:
        clips.append(video(lookup[c],a,b,label));print('video',c,flush=True)
    write(SP/'media_manifest.json',dict(clips=clips,local_only=True,uploaded=False,ranking_frozen_before_video_sha256=sha(SP/'soccer_timing_rule.json')))
    body=['<!doctype html><meta charset="utf-8"><title>handoff27 本机证据</title><style>body{font:16px sans-serif;max-width:1250px;margin:auto}video,img{max-width:100%}td,th{border:1px solid #bbb;padding:6px}table{border-collapse:collapse}</style><h1>handoff27 联合指标与逐局证据</h1><p>原生/严格/原J保持原样；下表60Hz首次越界按已下发指令对齐。CSV含逐拍控制层、名义间隙、实际关节与物体变化。名义几何不是接触力。</p>']
    for c in clips:body.append(f'<p>{c["card"]} 拍号{c["start"]}–{c["end"]-1}</p><button onclick="this.nextElementSibling.play()">播放本段</button><video controls muted preload="metadata" src="{c["path"]}"></video>')
    body.append('<h2>全部预分配局及指定旧局</h2><table><tr><th>卡/布局</th><th>第二球确认拍</th><th>首次正式越界步</th><th>联合事件</th><th>原始派生证据</th></tr>')
    for r,key in items:
        f=r.get('joint60_data',{}).get('first_formal');second=r.get('confirmations',[None,None])[1];links=f'<a href="records/{r["study"]}_{r["card"]}.json">逐局JSON</a>'
        if key:links+=f' · <a href="timelines/{key}.csv">逐拍CSV</a> · <a href="timelines/{key}.png">共轴图</a>'
        body.append(f'<tr><td>{r["card"]}/{r["layout"]}</td><td>{second}</td><td>{None if f is None else f["physics_step"]}</td><td>{r.get("joint_event_success")}</td><td>{links}</td></tr>')
    body.append('</table>');(SP/'index.html').write_text('\n'.join(body));print('local index ready',flush=True)
if __name__=='__main__':main()
