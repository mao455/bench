"""Original camera frames plus independently ray-tested measured mesh overlaps."""
import io,json
import numpy as np,h5py,trimesh
from PIL import Image,ImageDraw
from b2d.lab.core import *
from .geometry import Geometry

def build():
    sp=LAB/'studies/reach27';g=Geometry();report=[]
    cases=[('20261217_214038_bf02dcd2',1683),('20261217_215311_e04bea2e',1702)]
    for rid,ep in cases:
        run=LAB/'runs'/rid;geo=read(sp/'geometry'/f'{rid}_{ep}.json');l=read(run/f'audit/layout_episode_{ep:06d}.json');names=l['active_joint_names']
        frame=max(geo['frames'],key=lambda r:len(r['intersections']));tick=frame['tick'];rec=next((run/'recordings').rglob(f'episode_{ep:06d}.hdf5'))
        with h5py.File(rec) as f:
            q=dict(zip(names,map(float,f['robot/qpos'][tick])));Ts=g.poses(q)
            ticks=[0,geo['first_anomaly']['tick'],tick,next((i for i in range(tick+1,400) if len(geo['frames'][i]['intersections'])==0),399)]
            canvas=Image.new('RGB',(640*3,510*len(ticks)),'white');draw=ImageDraw.Draw(canvas)
            for row,t in enumerate(ticks):
                for col,cam in enumerate(('cam_overhead','cam_stereo_left','cam_wrist_right')):
                    raw=f[f'cameras/{cam}/rgb'][t];img=Image.open(io.BytesIO(np.asarray(raw,dtype=np.uint8).tobytes())).convert('RGB');canvas.paste(img,(col*640,row*510+30));draw.text((col*640+8,row*510+8),f'Original run {ep} | tick {t} ({t/20:.2f}s) | {cam}',fill='black')
            canvas.save(sp/f'original_frames_{ep}.jpg',quality=92)
        pair=('forearm_link','right_palm_link');meshes=[]
        for name in pair:
            i=g.names.index(name);v,faces=g.meshes[i];T=Ts[name];mesh=trimesh.Trimesh(vertices=v@T[:3,:3].T+T[:3,3],faces=faces,process=True);meshes.append(mesh)
        lo=np.maximum(meshes[0].bounds[0],meshes[1].bounds[0]);hi=np.minimum(meshes[0].bounds[1],meshes[1].bounds[1]);points=np.array(np.meshgrid(*[np.linspace(a,b,13)[1:-1] for a,b in zip(lo,hi)])).reshape(3,-1).T
        inside=[m.contains(points) for m in meshes];both=points[inside[0]&inside[1]]
        edge=meshes[1].vertices[meshes[1].edges_unique];vectors=edge[:,1]-edge[:,0];length=np.linalg.norm(vectors,axis=1);dirs=vectors/length[:,None]
        hits,rays,triangles=meshes[0].ray.intersects_location(edge[:,0],dirs,multiple_hits=True)
        distance=np.sum((hits-edge[rays,0])*dirs[rays],axis=1);crossing=(distance>1e-7)&(distance<length[rays]-1e-7)
        crossing_count=int(np.sum(crossing))
        margins=[]
        if len(both):
            for m in meshes:margins.append(trimesh.proximity.closest_point(m,both)[1])
        report.append(dict(run=rid,episode=ep,tick=tick,pair=pair,watertight=[m.is_watertight for m in meshes],overlap_aabb_m=[lo.tolist(),hi.tolist()],independent_surface_crossings=crossing_count,containment_limit='palm mesh not watertight; inside count and surface distance are diagnostics, not certified penetration',grid_points=len(points),strictly_inside_both=int(len(both)),maximum_distance_to_surfaces_mm=float(np.min(margins,axis=0).max()*1000) if margins else None,method='independent trimesh ray triangle containment; FCL not used for this result',source='actual measured q, nominal URDF collision surfaces; no contact force',original_frames=f'original_frames_{ep}.jpg'))
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        fig=plt.figure(figsize=(10,8));ax=fig.add_subplot(projection='3d')
        for mesh,color in zip(meshes,('steelblue','darkorange')):
            ax.add_collection3d(Poly3DCollection(mesh.triangles,facecolors=color,edgecolor='none',alpha=.35))
        if len(both):ax.scatter(*both.T,s=6,c='red',label='inside both meshes')
        bounds=np.vstack([m.bounds for m in meshes]);center=bounds.mean(0);radius=(bounds.max(0)-bounds.min(0)).max()/2
        ax.set_xlim(center[0]-radius,center[0]+radius);ax.set_ylim(center[1]-radius,center[1]+radius);ax.set_zlim(center[2]-radius,center[2]+radius);ax.set_xlabel('base x / m');ax.set_ylabel('base y / m');ax.set_zlabel('base z / m');ax.set_title(f'Measured episode {ep}, tick {tick}; forearm vs palm\nNominal meshes, not force measurements');ax.view_init(elev=25,azim=-35);fig.savefig(sp/f'mesh_overlap_{ep}.png',dpi=160);plt.close(fig)
    write(sp/'independent_overlap_review.json',report);print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':build()
