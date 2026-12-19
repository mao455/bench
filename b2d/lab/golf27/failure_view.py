"""Local video/plots selected by actual joint and feedback events, not fixed object ticks."""
import io
from collections import Counter
import numpy as np,h5py
from PIL import Image,ImageDraw
from b2d.lab.core import LAB,read,write,sha,lines
from b2d.lab.reach27.geometry import events
from .state import SP
from .media import build,frame

def longest(events_list,key,value):
    best=[];block=[];last=None
    for e in events_list:
        if e.get(key)==value and (last is None or e['tick']==last+1):block.append(e)
        elif e.get(key)==value:block=[e]
        else:block=[]
        if len(block)>len(best):best=block.copy()
        last=e['tick']
    return None if not best else dict(start_tick=best[0]['tick'],end_tick=best[-1]['tick'],ticks=len(best))

def analyze(cid):
    card=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/card['run_id'];ev=events(run,card['episodes'][0]);record=read(SP/'records'/f'golf27_{cid}.json');series=np.load(SP/'series'/f'golf27_{cid}.npz');signals=np.load(SP/'signals'/f'{run.name}_{card["episodes"][0]}.npz');layout=read(run/f'audit/layout_episode_{card["episodes"][0]:06d}.json');names=layout['active_joint_names'];choices=[e for e in ev if e['skill_event']=='ACT_measured_reference_choice'];brake=longest(choices,'selected','checked_arm_brake');fault=record.get('joint60_data',{}).get('first_formal');joint=names.index(fault['joint']) if fault else int(np.argmax(np.max(abs(series['q60']-series['a60']),axis=0)));center=int(fault['issued_policy_tick']) if fault else (brake['start_tick'] if brake else next((e['tick'] for e in ev if e['skill_event']=='bridge_measured_arrival'),400));start=max(0,center-55);end=min(len(signals['q']),center+90);clip=build(cid,start,end)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    x=series['physics_steps']/3;qx=np.arange(len(signals['q']))-1/3;fig,axes=plt.subplots(4,1,sharex=True,figsize=(13,10));axes[0].plot(x,series['q60'][:,joint],label='measured60Hz '+names[joint]);axes[0].plot(x,series['a60'][:,joint],label='current issued target');axes[0].axhline(layout['lower'][joint],color='k',ls='--');axes[0].axhline(layout['upper'][joint],color='k',ls='--');axes[0].set_ylabel('rad');axes[1].plot(x,series['ex60'][:,joint],label='selected joint excess');axes[1].plot(x,series['ex60'].max(1),label='all-joint maximum');axes[1].axhline(1e-4,color='k',ls=':');axes[1].axhline(.005,color='r',ls='--');axes[1].set_ylabel('rad')
    axes[2].plot(qx,1000*(signals['C'][:,1,2]-signals['C'][0,1,2]),label='golf vertical displacement');axes[2].plot(qx,1000*np.linalg.norm(signals['C'][:,1,:2]-signals['C'][0,1,:2],axis=1),label='golf horizontal displacement');axes[2].set_ylabel('mm')
    arms=[names.index(n) for side in ['right_arm','left_arm'] for n in layout['groups'][side]];measured=np.vstack([np.zeros(len(names)),np.diff(signals['q'],axis=0)]);axes[3].plot(qx,np.max(abs(measured[:,arms]),axis=1),label='measured arm increment / input frame');axes[3].plot(x,np.max(abs(series['q60'][:,arms]-series['a60'][:,arms]),axis=1),label='arm tracking error');axes[3].set_ylabel('rad');axes[3].set_xlabel('physics step / 3; recorded object and q frames at tick - 1/3')
    for ax in axes:
        if fault:ax.axvline(fault['physics_step']/3,color='r',alpha=.5,label='first formal joint fault')
        if brake:ax.axvspan(brake['start_tick'],brake['end_tick'],alpha=.1,color='orange',label='consecutive checked arm brake')
        ax.set_xlim(start,end);ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.suptitle(cid+': '+('first actual violating joint' if fault else 'largest tracking-error joint; no formal violation'));fig.tight_layout();plot=SP/'plots'/f'{cid}_failure_window.png';fig.savefig(plot,dpi=140);plt.close(fig)
    source=next((run/'recordings').rglob('*.hdf5'));sheet=Image.new('RGB',(2560,1536));ticks=[start,center,max(start,center+1),min(end-1,center+35)]
    with h5py.File(source) as f:
        for i,t in enumerate(ticks):sheet.paste(frame(f,t,cid),(i%2*1280,i//2*768))
    sheet_path=SP/'plots'/f'{cid}_failure_frames.png';sheet.save(sheet_path)
    report=dict(card=cid,first_formal=fault,plotted_joint=names[joint],longest_brake=brake,reference_choices=dict(Counter(e.get('selected') for e in choices)),clip=clip,plot=str(plot),contact_sheet=str(sheet_path),frame_ticks=ticks,clock='q/frame t maps to physics3t-1; action t drives3t..3t+2; exact RGB exposure time remains unknown',native_outcome='use original score, not this diagnostic',source_sha256=sha(source));write(SP/'failure_views'/f'{cid}.json',report);print(report,flush=True)
if __name__=='__main__':
    import sys
    for card in sys.argv[1:]:analyze(card)
