"""Offline exact nominal collision meshes. No policy imports; no contact-force claim."""
from pathlib import Path
import itertools,json,xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
import trimesh,fcl
from b2d.lab.core import PROJECT,sha,digest,read,write
URDF=PROJECT/'data/dex2bench_dataset/Robots_p/ur5+wuji/urdf/Multi_UR5_wuji_with_flange.urdf'

def origin(node):
    T=np.eye(4)
    if node is not None:
        T[:3,3]=np.fromstring(node.get('xyz','0 0 0'),sep=' ')
        T[:3,:3]=Rotation.from_euler('xyz',np.fromstring(node.get('rpy','0 0 0'),sep=' ')).as_matrix()
    return T

def group(name):
    if name.startswith(('right_finger','right_palm')):return 'right_hand'
    if name.startswith(('left_finger','left_palm')):return 'left_hand'
    return 'left_arm' if name.startswith(('L_','l_')) else 'right_arm'

class Geometry:
    def __init__(self,path=URDF):
        self.path=Path(path);root=ET.parse(path).getroot();self.joints=[];self.required=[]
        components={l.get('name'):l.get('name') for l in root.findall('link')}
        def find(x):
            while components[x]!=x:x=components[x]
            return x
        edges=[]
        for j in root.findall('joint'):
            if j.find('parent') is None:continue
            a=j.find('parent').get('link');b=j.find('child').get('link');kind=j.get('type');name=j.get('name')
            axis=j.find('axis');v=np.array([1.,0,0]) if axis is None else np.fromstring(axis.get('xyz'),sep=' ')
            self.joints.append((a,b,name,kind,origin(j.find('origin')),v))
            if kind=='fixed':components[find(b)]=find(a)
            else:self.required.append(name);edges.append((a,b))
        self.components={n:find(n) for n in components};self.adjacent={frozenset((find(a),find(b))) for a,b in edges}
        children={x[1] for x in self.joints};self.roots=[n for n in components if n not in children]
        ordered=[];done=set(self.roots);pending=self.joints.copy()
        while pending:
            ready=[j for j in pending if j[0] in done]
            if not ready:raise ValueError('Cyclic/disconnected kinematic chain')
            for j in ready:ordered.append(j);done.add(j[1]);pending.remove(j)
        self.joints=ordered;self.meshes=[];self.names=[];self.models=[];self.bounds=[];self.hashes={str(path.relative_to(PROJECT)):sha(path)}
        for l in root.findall('link'):
            for ci,c in enumerate(l.findall('collision')):
                m=c.find('geometry/mesh')
                if m is None:raise ValueError('Unsupported nominal collision primitive')
                mp=(path.parent/m.get('filename')).resolve();mesh=trimesh.load(mp,force='mesh',process=False)
                vertices=np.asarray(mesh.vertices)*np.fromstring(m.get('scale','1 1 1'),sep=' ')
                T=origin(c.find('origin'));vertices=vertices@T[:3,:3].T+T[:3,3]
                model=fcl.BVHModel();model.beginModel(len(vertices),len(mesh.faces));model.addSubModel(vertices,np.asarray(mesh.faces,dtype=np.int32));model.endModel()
                self.names.append(l.get('name'));self.meshes.append((vertices,np.asarray(mesh.faces)));self.models.append(model)
                self.bounds.append((vertices.min(0),vertices.max(0)));self.hashes[str(mp.relative_to(PROJECT))]=sha(mp)
        self.bounds=np.asarray(self.bounds);self.pairs=[];self.excluded=[]
        for i,j in itertools.combinations(range(len(self.names)),2):
            a,b=self.names[i],self.names[j];ga,gb=group(a),group(b);ca,cb=find(a),find(b);reason=None
            if ca==cb:reason='同一固定刚体组件，装配网格可重叠'
            elif frozenset((ca,cb)) in self.adjacent:reason='固定组件收缩后的直接相邻运动关节，设计连接'
            elif ga==gb and ga.endswith('_hand'):reason='同一只手内部指间接触不在本轮M自碰撞覆盖，抓持接触另记'
            if reason:self.excluded.append(dict(pair=[a,b],reason=reason))
            else:self.pairs.append((i,j))
        self.pairs=np.array(self.pairs,dtype=int);self.centers=self.bounds.mean(1);self.half=(self.bounds[:,1]-self.bounds[:,0])/2
        self.definition={'version':'reach27-M-v1','urdf_sha256':sha(path),'mesh_hashes':self.hashes,'pairs':[[self.names[i],self.names[j]] for i,j in self.pairs],
            'excluded':self.excluded,'sampling':'all recorded pre-action q at20Hz; between-frame motion unknown, no interpolated pass',
            'intersection':'FCL BVH triangle surface intersection; nominal collision meshes, no force evidence',
            'coverage':'both hands versus both arms, cross hands, cross arms, same-arm nonadjacent rigid components',
            'withdrawal':'every participating hand gap>40mm and palm distance>150mm for10measured ticks beforeH; ball upper radius55mm+geometry15mm',
            'table_box':'not part of self-intersection M; separate diagnostics; object grasp contacts allowed'}
        self.definition_hash=digest(self.definition)
    def validate(self,names,qs):
        if len(names)!=len(set(names)) or set(names)!=set(self.required):raise ValueError('Joint mapping missing/extra/duplicate')
        if qs.ndim!=2 or qs.shape[1]!=len(names) or not np.isfinite(qs).all():raise ValueError('Invalid measured q/frame dimensions')
    def poses(self,q):
        if set(q)!=set(self.required):raise ValueError('Joint mapping mismatch')
        out={n:np.eye(4) for n in self.roots}
        for a,b,n,kind,T,axis in self.joints:
            M=np.eye(4)
            if kind in ('revolute','continuous'):M[:3,:3]=Rotation.from_rotvec(axis*q[n]).as_matrix()
            elif kind=='prismatic':M[:3,3]=axis*q[n]
            out[b]=out[a]@T@M
        return out
    def check(self,q,minimum=False):
        poses=self.poses(q);Ts=np.array([poses[n] for n in self.names]);R=Ts[:,:3,:3];t=Ts[:,:3,3]
        centers=np.einsum('nij,nj->ni',R,self.centers)+t;half=np.einsum('nij,nj->ni',np.abs(R),self.half)
        lo=centers-half;hi=centers+half;i,j=self.pairs.T
        gaps=np.maximum(np.maximum(lo[i]-hi[j],lo[j]-hi[i]),0);lower=np.linalg.norm(gaps,axis=1)
        ids=np.argsort(lower) if minimum else np.flatnonzero(lower<=1e-10)
        objects={};collisions=[];best=float('inf');closest=None
        def obj(k):
            if k not in objects:objects[k]=fcl.CollisionObject(self.models[k],fcl.Transform(R[k],t[k]))
            return objects[k]
        for k in ids:
            if minimum and lower[k]>best+1e-10:break
            a,b=self.pairs[k];result=fcl.CollisionResult();fcl.collide(obj(a),obj(b),fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),result)
            if result.is_collision:
                collisions.append([self.names[a],self.names[b]]);best=0.;closest=collisions[-1]
            elif minimum:
                d=float(fcl.distance(obj(a),obj(b),fcl.DistanceRequest(),fcl.DistanceResult()))
                if 0<=d<best:best=d;closest=[self.names[a],self.names[b]]
        return dict(intersections=collisions,minimum_surface_gap_m=None if not np.isfinite(best) else best,closest=closest,broadphase_count=int(np.sum(lower<=1e-10)))

def events(run,episode):
    # A shared policy server resets tick per episode; keep explicit sequence blocks.
    blocks=[];current=[];last=-1
    for line in (Path(run)/'policy.log').read_text(errors='replace').splitlines():
        try:r=json.loads(line)
        except (ValueError,TypeError):continue
        if 'skill_event' not in r:continue
        if r['tick']<last:blocks.append(current);current=[]
        current.append(r);last=r['tick']
    if current:blocks.append(current)
    start=read(Path(run)/'manifest.json')['plan']['start'];idx=episode-start
    return blocks[idx] if idx<len(blocks) else []

def audit_episode(run,ep,geom=None):
    import h5py
    from b2d.lab.geometry import Robot,hand_bounds,clearances
    run=Path(run);g=geom or Geometry();layout=read(run/f'audit/layout_episode_{ep:06d}.json');names=layout['active_joint_names'];recording=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
    with h5py.File(recording) as f:
        qs=f['robot/qpos'][:];commands=f['action/commanded'][:];n=int(f['meta/frame_count'][()]);poses=f['objects/obj_144_table_tennis_5/pose_world'][:]
        # The native condition uses an object-local center offset, not its actor origin.
    g.validate(names,qs);g.validate(names,commands)
    if n!=len(qs) or n!=len(commands) or n<400:raise ValueError('Missing/censored measured frames')
    ev=events(run,ep);dec={e['tick']:e for e in ev if e['skill_event']=='decision'}
    robot=Robot(URDF);bounds=hand_bounds(URDF);cross=[];logerr=[];frame_rows=[];cmd_rows=[]
    for tick,qv in enumerate(qs):
        q=dict(zip(names,map(float,qv)));res=g.check(q,minimum=True);res['tick']=tick;res['phase']=dec.get(tick,{}).get('mode','unknown');frame_rows.append(res)
        if tick in (0,1,n//2,n-1):
            pp=g.poses(q)
            for ln in g.names:cross.append(float(np.max(np.abs(pp[ln]-robot.pose(q,ln)))))
        if tick in dec:logerr.append(float(np.linalg.norm(g.poses(q)['right_palm_link'][:3,3]-dec[tick]['palm'])))
        cr=g.check(dict(zip(names,map(float,commands[tick]))));
        if cr['intersections']:cmd_rows.append(dict(tick=tick,pairs=cr['intersections']))
    if logerr and max(logerr)>1e-5:raise ValueError(f'Mapping/time mismatch versus logged preaction palm: {max(logerr)}m')
    bad=[r for r in frame_rows if r['intersections']];closest=min(frame_rows,key=lambda r:r['minimum_surface_gap_m'] if r['minimum_surface_gap_m'] is not None else float('inf'))
    wrists={}
    for name in names:
        if 'wrist_' not in name:continue
        v=qs[:,names.index(name)];dv=np.diff(v);u=np.unwrap(v);du=np.diff(u)
        wrists[name]={'cumulative_raw_rad':float(np.abs(dv).sum()),'cumulative_unwrapped_rad':float(np.abs(du).sum()),'max_raw_step_rad':float(np.abs(dv).max()),'max_unwrapped_step_rad':float(np.abs(du).max()),'wrap_jumps':int(np.sum(np.abs(dv)>np.pi)),'range_rad':[float(v.min()),float(v.max())]}
    # Import only independent nominal geometry and official object-center rule, never policy code.
    import yaml,sys
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'));from success import state_utils as su
    cfg=yaml.safe_load((PROJECT/'data/Bench2Dex/scenes/27_ball_box_loading.yaml').read_text());zone=next(x for x in cfg['metrics']['stages'][0]['success_condition']['conditions'] if x['type']=='object_in_container_zone')
    baseR=np.array([[0,-1,0],[1,0,0],[0,0,1]]);translation=np.array([.5,-.43,.75]);withdraw={};participating=[]
    for side in ('right','left'):
        idx=[names.index(x) for x in layout['groups'][side+'_arm']+layout['groups'][side+'_hand']]
        if float(np.max(np.abs(commands[:,idx]-commands[0,idx])))>.03:participating.append(side)
        yes=[]
        for qv,p in zip(qs,poses):
            q=dict(zip(names,map(float,qv)));C=baseR.T@(su.quat_rotate_vector(p,zone['object_center_offset'])-translation);cl=clearances(robot,bounds,q,C)
            yes.append(cl[side]>.04 and np.linalg.norm(robot.pose(q,side+'_palm_link')[:3,3]-C)>.15)
        # Withdrawal must follow participation and release, not the initial distant home pose.
        release=next((e['tick'] for e in ev if e['skill_event']=='transition' and e.get('next_mode')=='release'),None)
        withdraw[side]=None if release is None else next((i for i in range(release,351) if all(yes[i:i+10])),None)
    M='fail' if bad else ('pass' if participating and all(withdraw[s] is not None for s in participating) else 'unknown')
    return dict(run=run.name,episode=ep,recording=str(recording),recording_sha256=sha(recording),layout_sha256=sha(run/f'audit/layout_episode_{ep:06d}.json'),definition_hash=g.definition_hash,n=n,M=M,
        geometry='intersection' if bad else 'no_intersection_detected',first_anomaly=bad[0] if bad else None,anomaly_ticks=len(bad),minimum=closest,wrists=wrists,participating_hands=participating,withdraw_ticks=withdraw,
        fk_crosscheck_max_m=max(cross),logged_palm_max_m=max(logerr) if logerr else None,frames=frame_rows,command_intersections=cmd_rows,
        limitation='20Hz measured nominal mesh surface intersection; no force or continuous-time safety claim; initial20Hz recording only; camera capture wall-time unmeasured')

if __name__=='__main__':
    import sys,time
    from b2d.lab.core import LAB
    g=Geometry();sp=LAB/'studies/reach27';dest=sp/'geometry';dest.mkdir(exist_ok=True)
    definition=PROJECT/'configs/research/reach27/M-v1.json'
    if definition.exists():
        if read(definition)!=g.definition:raise ValueError('M coverage drift')
    else:write(definition,g.definition)
    rows=read(sp/'legacy_inventory.json') if len(sys.argv)<2 or sys.argv[1]=='legacy' else [dict(run=sys.argv[1],episode=sys.argv[2])]
    rows=sorted(rows,key=lambda r:(int(r['episode'])!=1702,int(r['episode'])!=1683))
    for r in rows:
        out=dest/f"{r['run']}_{r['episode']}.json"
        if out.exists():continue
        t=time.time()
        try:result=audit_episode(LAB/'runs'/r['run'],int(r['episode']),g)
        except Exception as e:result=dict(run=r['run'],episode=int(r['episode']),M='unknown',geometry='unknown',error=repr(e))
        result['audit_wall_s']=time.time()-t;write(out,result)
        print(json.dumps({k:v for k,v in result.items() if k not in ('frames','wrists','command_intersections')},ensure_ascii=False),flush=True)


from .state import SP
from b2d.lab.core import LAB, write
if __name__ == '__main__':
    import sys
    run,ep=sys.argv[1],int(sys.argv[2])
    try:result=audit_episode(LAB/'runs'/run,ep)
    except Exception as e:result=dict(M='unknown',geometry='unknown',error=repr(e))
    write(SP/'geometry'/f'{run}_{ep}.json',result)
