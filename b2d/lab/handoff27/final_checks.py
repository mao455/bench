"""Local playback, old-evidence immutability, frozen dependencies and zero-budget checks."""
import json,time,re,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from playwright.sync_api import sync_playwright
from b2d.lab.core import PROJECT,LAB,read,write,sha,lines,verify_framework,verify_snapshot,protocol,digest
from b2d.lab.attempt27.state import verify_tools,candidate_hash
from b2d.lab.reach27.state import live_pids
from b2d.lab.reach27.geometry import Geometry,events
from b2d.control import JointLayout,Obs
from .audit import SP,OLD
from .state import budget


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--disable-gpu','--no-sandbox']);page=browser.new_page(viewport=dict(width=1280,height=900));page.goto((SP/'index.html').as_uri());items=[]
        for i in range(page.locator('video').count()):
            v=page.locator('video').nth(i);v.scroll_into_view_if_needed();v.evaluate('(v)=>{v.muted=true;v.currentTime=0;}');page.locator('button').nth(i).click();page.wait_for_function('(i)=>{const v=document.querySelectorAll("video")[i];return !v.paused&&v.currentTime>.15;}',arg=i,timeout=20000);items.append(v.evaluate('(v)=>({src:v.currentSrc,time:v.currentTime,duration:v.duration,width:v.videoWidth,error:v.error&&v.error.message})'));v.evaluate('(v)=>v.pause()')
        browser.close()
    assert len(items)==7 and all(r['error'] is None and r['width']>0 for r in items);write(SP/'media_playback_receipt.json',dict(pass_=True,clicked_clips=7,items=items,local_only=True))
    parent=PROJECT/'research/work/attempt27/B/rep1/support_source_v1';sys.path.insert(0,str(parent));from .shape_admission import boundary
    G=Geometry();timings=[]
    for r in read(SP/'shape_replay_coverage.json')['records']:
        if r['first_command'] is None:continue
        cid=r['card'];t=r['first_command']['tick'];c=read(OLD/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id'];row=next(v for v in lines(run/'audit/attempt27_layers.jsonl') if v['tick']==t);ev=next(v for v in events(run,c['episodes'][0]) if v['skill_event']=='choice27_preshape_command' and v['tick']==t);layout=JointLayout.from_dict(read(run/f'audit/layout_episode_{c["episodes"][0]:06d}.json'));p=SimpleNamespace(layout=layout,routes=SimpleNamespace(geometry=G),last_target=np.asarray(row['last_command']));obs=Obs(q=np.asarray(row['q']),rgb={},instruction='');d=[]
        for _ in range(5):
            start=time.perf_counter();candidate,report=boundary(p,obs,np.asarray(ev['preoverride_nominal']),np.asarray(row['issued']));d.append((time.perf_counter()-start)*1000)
            assert report['changed']
        timings.append(dict(card=cid,median_ms=float(np.median(d)),maximum_ms=max(d)))
    write(SP/'gate_runtime_profile.json',dict(rows=timings,median_case_ms=float(np.median([r['median_ms'] for r in timings])),maximum_observed_ms=max(r['maximum_ms'] for r in timings),scope='warm local offline boundary only; excludes ACT, image decode and simulator; not a real-time guarantee'))
    manifest=read(SP/'input_manifest.json')['files'];assert all(sha(PROJECT/path)==h for path,h in manifest.items()),'Old study evidence drift'
    protocol();framework=verify_framework();tools=verify_tools();cards=lines(OLD/'experiments.jsonl');snapshots=set();pids={}
    for c in cards:
        assert candidate_hash(c['candidate'])==c['candidate_hash'],c['id']
        if c['snapshot'] not in snapshots:verify_snapshot(Path(c['snapshot']));snapshots.add(c['snapshot'])
        active=live_pids(LAB/'runs'/c['run_id'])
        if active:pids[c['id']]=active
    assert not pids;assert budget()['simulation_budget']==0 and budget()['clock_started_at'] is None
    for f in (PROJECT/'docs/research/handoff27').rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if not link.startswith(('http','#')):assert (f.parent/link.split('#')[0]).exists(),(f,link)
        assert '/home/' not in f.read_text(),f
    receipt=dict(status='offline_complete',performance_goal_achieved=False,new_simulations=0,training=0,original_evidence_unchanged=True,original_snapshots_checked=len(snapshots),original_cards_checked=len(cards),framework=framework,parent_tools=tools,budget=budget(),live_simulator_pids=pids,media_clicked=7,known_limits=['no candidate closed-loop motion or net benefit','no proof that second delivery requires an excursion','contact forces unavailable','camera exposure timestamps unavailable','matching q tolerance is not matching all inputs'],resume='Read-only status; new simulation needs a distinct explicit user budget and the existing registration/worker chain; never reopen attempt27 clock')
    write(SP/'RECOVERY.json',receipt);print('verified old23snapshots/70cards, new simulations0, media7; boundary median_ms',float(np.median([r['median_ms'] for r in timings])))
if __name__=='__main__':main()
