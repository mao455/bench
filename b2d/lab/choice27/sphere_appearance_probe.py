"""Read-only RGB candidate evidence. Native labels never choose a proposal."""
import io, sys
import cv2, h5py, numpy as np
from PIL import Image, ImageDraw
from b2d.lab.core import PROJECT, LAB, read, write
from .state import SP


def proposals(image):
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    hsv=cv2.cvtColor(image,cv2.COLOR_RGB2HSV)
    out=[]
    for sigma in (1.,2.,3.):
        smooth=cv2.GaussianBlur(gray,(0,0),sigma)
        gx=cv2.Sobel(smooth,cv2.CV_32F,1,0);gy=cv2.Sobel(smooth,cv2.CV_32F,0,1)
        circles=cv2.HoughCircles(smooth,cv2.HOUGH_GRADIENT,1,8,param1=70,param2=12,minRadius=5,maxRadius=16)
        if circles is None:continue
        for u,v,r in circles[0]:
            u,v,r=map(float,(u,v,r))
            if not (2*r<u<image.shape[1]-2*r and 2*r<v<image.shape[0]-2*r):continue
            yy,xx=np.ogrid[int(v-2*r):int(v+2*r)+1,int(u-2*r):int(u+2*r)+1]
            rho=np.hypot(xx-u,yy-v);inner=rho<.6*r;ring=(rho>1.2*r)&(rho<1.7*r)
            patch=gray[yy.min():yy.max()+1,xx.min():xx.max()+1]
            hp=hsv[yy.min():yy.max()+1,xx.min():xx.max()+1]
            white=float(np.mean(((hp[:,:,1]<100)&(hp[:,:,2]>85))[inner]))
            if white<.85:continue
            theta=np.arange(48)*2*np.pi/48;cx=np.cos(theta);sy=np.sin(theta)
            us=np.round(u+r*cx).astype(int);vs=np.round(v+r*sy).astype(int)
            dx=gx[vs,us];dy=gy[vs,us];mag=np.hypot(dx,dy)
            inward=-(dx*cx+dy*sy);coherence=float(np.sum(abs(inward))/max(1.,np.sum(mag)))
            inward_fraction=float(np.mean(inward>8));coverage=float(np.mean(abs(inward)>8))
            contrast=float(np.mean(patch[inner])-np.mean(patch[ring]));texture=float(np.std(patch[inner]))
            score=coherence*coverage/(1+texture/20)
            out.append(dict(pixel=[u,v,r],sigma=sigma,white=white,radial_coherence=coherence,edge_coverage=coverage,inward_fraction=inward_fraction,interior_std=texture,inner_minus_outer=contrast,score=score))
    return sorted(out,key=lambda d:-d['score'])


def main(cid):
    sys.path.insert(0,str(PROJECT/'data/Bench2Dex'))
    from success.state_utils import quat_rotate_vector
    c=read(SP/'cards'/f'{cid}.json');run=LAB/'runs'/c['run_id']
    path=next((run/'recordings').rglob('*.hdf5'));rows=[]
    canvas=Image.new('RGB',(1280,1000),'white');draw=ImageDraw.Draw(canvas)
    with h5py.File(path) as f:
        for k,t in enumerate((370,400,410,430)):
            im=np.asarray(Image.open(io.BytesIO(np.asarray(f['cameras/cam_overhead/rgb'][t],np.uint8).tobytes())).convert('RGB'))
            pred=proposals(im)
            truth=quat_rotate_vector(f['objects/obj_058_golf_ball_4/pose_world'][t],[-.0065395,-.0304375,.0209435])
            F=640*15/20.955;depth=1.8-truth[2];uv=np.array([320+F*truth[0]/depth,240-F*truth[1]/depth])
            labeled=[dict(d,nominal_native_projection_error_px=float(np.linalg.norm(np.asarray(d['pixel'][:2])-uv))) for d in pred]
            rows.append(dict(tick=t,candidates=labeled,native_projected_pixel=uv.tolist()))
            img=Image.fromarray(im);dr=ImageDraw.Draw(img)
            for i,d in enumerate(pred[:12]):
                u,v,r=d['pixel'];dr.ellipse((u-r,v-r,u+r,v+r),outline=(200,60,60),width=1);dr.text((u+r,v),str(i),fill=(220,40,40))
            x=k%2*640;y=k//2*500;canvas.paste(img,(x,y+20));draw.text((x,y),f'{cid} tick {t} top12 legal RGB scores',fill='black')
    write(SP/f'{cid}_sphere_appearance_probe.json',dict(rows=rows,scope='Diagnostic only. All proposals and ranks computed from RGB before native-projection labels. Nominal projection error conflates camera calibration and object localization; not a true 3D error.'))
    canvas.save(SP/f'{cid}_sphere_appearance_probe.jpg')
    print(cid,[(r['tick'],[(round(d['score'],2),round(d['nominal_native_projection_error_px'],1),d['pixel']) for d in r['candidates'][:4]]) for r in rows],flush=True)


if __name__=='__main__':
    for cid in sys.argv[1:]:main(cid)
