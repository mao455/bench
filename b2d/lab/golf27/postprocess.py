"""Per-joint confirmation windows and same-clock plots for each newly harvested run."""
import numpy as np
from b2d.lab.core import LAB,read,write
from .state import SP
from .joints import first,measure_window


def joint_details(series,layout,confirmation):
    q,a,ex=series['q60'],series['a60'],series['ex60'];steps=series['physics_steps'];lo=np.array(layout['lower']);hi=np.array(layout['upper']);initial_velocity=np.full(q.shape[1],np.nan)
    velocity=np.vstack([initial_velocity,np.diff(q,axis=0)*60]);end=None if confirmation is None else min(len(q),3*confirmation)
    before=None if end is None else measure_window(q,a,ex,lo,hi,steps,0,end)
    after=None if end is None else measure_window(q,a,ex,lo,hi,steps,end,len(q))
    def context(k,j):
        if k is None:return None
        return dict(physics_step=int(steps[k]),issued_tick=int(series['policy_queries'][k]-1),q_rad=float(q[k,j]),issued_rad=float(a[k,j]),following_error_rad=float(q[k,j]-a[k,j]),velocity_rad_s=None if k==0 else float(velocity[k,j]),excess_rad=float(ex[k,j]),command_margin_rad=float(min(a[k,j]-lo[j],hi[j]-a[k,j])),direction='lower' if q[k,j]<lo[j] else 'upper')
    return [dict(joint=name,first_formal=context(first(ex[:,j]>1e-4),j),first_diagnostic=context(first(ex[:,j]>.005),j),before_confirmation=None if before is None else before[j],after_confirmation=None if after is None else after[j]) for j,name in enumerate(layout['active_joint_names'])]


def process(record):
    cid,ep,run=record['card'],record['layout'],record['run'];s=dict(np.load(SP/'series'/f'golf27_{cid}.npz'));x=dict(np.load(SP/'signals'/f'{run}_{ep}.npz'));layout=read(LAB/'runs'/run/f'audit/layout_episode_{ep:06d}.json');confirmation=record['confirmations'][1]
    details=joint_details(s,layout,confirmation);write(SP/'joint_records'/f'golf27_{cid}.json',dict(card=cid,joints=details,confirmation=confirmation,confirmation_end_step=None if confirmation is None else 3*confirmation-1,geometry_source=str(SP/'signals'/f'{run}_{ep}.npz'),geometry_clock='pre-action20Hz; current command drives next3physical steps; no force measurements'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names=layout['active_joint_names'];thumb=names.index('right_finger1_joint2');direct=[i for i,n in enumerate(names) if n in {f'right_finger{k}_joint{j}' for k in range(2,6) for j in (3,4)}];ticks=s['physics_steps']/3;qt=np.arange(len(x['q']))
    fig,axes=plt.subplots(4,1,sharex=True,figsize=(13,10))
    axes[0].plot(ticks,s['q60'][:,thumb],label='measured thumb j2');axes[0].plot(ticks,s['a60'][:,thumb],label='issued thumb j2');axes[0].axhline(layout['lower'][thumb],color='k',ls='--');axes[0].set_ylabel('rad')
    axes[1].plot(ticks,s['ex60'][:,thumb],label='thumb excess');axes[1].plot(ticks,s['ex60'][:,direct].max(1),label='8 direct distals max excess');axes[1].axhline(.0001,color='k',ls=':');axes[1].axhline(.005,color='r',ls='--');axes[1].set_ylabel('rad')
    axes[2].plot(qt,1000*(x['C'][:,1,2]-x['C'][0,1,2]),label='golf rise');axes[2].plot(qt,1000*np.linalg.norm(x['C'][:,1,:2]-x['C'][0,1,:2],axis=1),label='golf XY displacement');axes[2].set_ylabel('mm')
    axes[3].plot(qt,s['inside'][:,0],label='first ball spatially inside');axes[3].plot(qt,s['good'][:,1],label='golf strict per-frame predicate');axes[3].set_ylabel('predicate');axes[3].set_xlabel('policy tick (physics step / 3)')
    for ax in axes:
        for event in record.get('ownership_transitions',[]):
            if event['skill_event'] in ('choice27_preshape_trigger','bridge_measured_arrival'):ax.axvline(event['tick'],alpha=.3,color='grey')
        if confirmation is not None:ax.axvline(confirmation,alpha=.5,color='green')
        ax.legend();ax.grid(alpha=.2)
    fig.suptitle(f'{cid} / {ep}: original issued, measured, limits and object predicates');fig.tight_layout();(SP/'plots').mkdir(exist_ok=True);fig.savefig(SP/'plots'/f'{cid}_timeline.png',dpi=140);plt.close(fig)
