"""Private, portable videos made only from original executions; no simulation replay."""
import html,json,shutil,subprocess,zipfile
from pathlib import Path
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines
from .state import SP
from b2d.video import convert

def build(cards,archive=False):
    dest=SP/'videos';dest.mkdir(exist_ok=True);rows=[];seen=set()
    old=read(dest/'index.json') if (dest/'index.json').exists() else []
    previous={(r.get('run'),r.get('episode')):r for r in old}
    for cid in cards:
        origin=SP if cid.startswith('C') else LAB/'studies/reach27';cp=origin/'cards'/f'{cid}.json'
        if not cp.exists():rows.append(dict(card=cid,missing='card source missing'));continue
        c=read(cp);run=LAB/'runs'/c['run_id']
        for ep in c['episodes']:
            key=(run.name,ep)
            if key in seen:continue
            seen.add(key);sources=list((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'));movies=list((run/'videos').rglob(f'episode_{ep:06d}.mp4'));target=dest/f'{cid}_{ep}_{Path(c["candidate"]).name if c.get("candidate") else "P0"}.mp4'
            if not sources and not movies:rows.append(dict(card=cid,run=run.name,episode=ep,missing='original execution video and HDF camera frames unavailable'));continue
            if not target.exists():
                if movies:shutil.copy2(movies[0],target)
                else:convert(sources[0],target)
            source=sources[0] if sources else movies[0]
            source_hash=sha(source);movie_hash=sha(target);prior=previous.get(key,{})
            reuse=prior.get('source_sha256')==source_hash and prior.get('mp4_sha256')==movie_hash and isinstance(prior.get('decoded_frames'),int)
            if reuse:
                decoded=prior['decoded_frames']
            else:
                import imageio.v2 as imageio
                reader=imageio.get_reader(str(target));decoded=sum(1 for _ in reader);reader.close()
            if sources:
                import h5py
                with h5py.File(source) as f:expected=int(f['meta/frame_count'][()])
                if decoded!=expected:raise ValueError('Original/decoded count mismatch')
            summary=read(run/'audit/summary.json') if (run/'audit/summary.json').exists() else {};native=next((e for e in summary.get('episodes',[]) if e['episode']==ep),{})
            rows.append(dict(card=cid,run=run.name,episode=ep,version=Path(c['candidate']).name if c.get('candidate') else 'P0',file=target.name,source=str(source.relative_to(PROJECT)),source_sha256=source_hash,mp4_sha256=movie_hash,decoded_frames=decoded,frame_verification='previous full decode reused only after both source/movie SHA256 equality' if reuse else 'full current bitstream decode',native=native.get('native_success'),strict=native.get('strict_success'),strict_status=native.get('strict_status','unknown'),evidence='original recorded execution camera frames; no resimulation',key_ticks={'R089':[434,454,626,1151],'R102':[1030],'R104':[771,824,1025],'C088':[191,214,215,249,300],'C090':[1185,1186],'C095':[441,462,482,517,518],'C105':[503,512,527],'C113':[224,400,404,1189],'C115':[280,629,804,1080],'C118':[474,476,478]}.get(cid,[])))
    from b2d.lab.reach27.geometry import events
    scores={r['card_id']:r for r in lines(SP/'results.jsonl')}
    for row in rows:
        if 'run' not in row or 'file' not in row:continue
        run=LAB/'runs'/row['run'];ev=events(run,row['episode'])
        selected=[dict(tick=e['tick'],seconds=e['tick']/20,event=e['skill_event'],phase=e.get('next'),reason=e.get('reason')) for e in ev if e['skill_event'] in ('choice27_capture_transition','choice27_capture_exit','choice27_reference_prediction','choice27_cavity_correction_enabled','choice27_reference_integrator_enabled','choice27_residual_brake_trigger','choice27_preshape_trigger','choice27_preshape_release','choice27_preshape_finished','choice27_recurrent_shape_trigger','choice27_recurrent_release_finished','choice27_supported_takeover','choice27_ACT_handoff','choice27_active_view_trigger','choice27_active_view_arrived','choice27_active_view_reacquired')]
        row['key_events']=selected
        if selected:row['key_ticks']=sorted(set(row['key_ticks']+[e['tick'] for e in selected]))
        if row['card'] in scores:
            score=scores[row['card']];row['engineering']={k:score[k] for k in ('Q1','M','J400','Jfull','native_strict_Jfull','retained_stages')};row['runtime']=read(run/'status.json').get('state')
        if row['card']=='R089':row['joint_caution']='Native/strict success with right finger5 joint3 measured excess2.336244rad; not qualified deployment evidence.'
        if row['card']=='R104':row['observation_caution']='Estimated palm-local center changes25.448mm but corrected true relative shift1.616mm; not proven deformation or slip.'
    write(dest/'index.json',rows)
    parts=['<!doctype html><html lang="zh"><meta charset="utf-8"><title>choice27 原执行录像</title><style>body{font:16px sans-serif;max-width:1100px;margin:30px auto}video{width:100%}article{margin-bottom:40px}</style><h1>choice27 原执行录像</h1><p>仅原始执行；分数与额外异常分列。关节合规不能由成功分代替。</p>']
    for r in rows:
        parts.append('<article><h2>'+html.escape(f"{r['card']} / {r.get('version','unknown')} / layout {r.get('episode','unknown')}")+'</h2>')
        if 'file' in r:parts.append(f'<video controls preload="metadata" src="{html.escape(r["file"])}"></video><p>Native={r["native"]}; strict={r["strict_status"]}; key ticks={r["key_ticks"]}; seconds={[round(t/20,2) for t in r["key_ticks"]]}</p>')
        parts.append('<pre>'+html.escape(json.dumps(r,ensure_ascii=False,indent=2))+'</pre></article>')
    (dest/'index.html').write_text('\n'.join(parts)+'</html>')
    if archive:
        target=SP/'review_videos.zip'
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_STORED) as z:
            for p in sorted(dest.iterdir()):
                if p.is_file():z.write(p,'videos/'+p.name)
    return rows
if __name__=='__main__':
    import sys
    print(json.dumps(build(sys.argv[1:]),ensure_ascii=False))
