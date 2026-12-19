"""Current-image radial edge contours for disconnected sphere silhouettes.

Hough circles propose search windows; accepted geometry still uses fisheye
unit-ray cone fitting and the original current-q/support/robot checks.
"""
import cv2
import numpy as np


def additional_contours(image):
    gray=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY);blur=cv2.GaussianBlur(gray,(3,3),.8);edges=cv2.Canny(blur,40,110)
    circles=cv2.HoughCircles(blur,cv2.HOUGH_GRADIENT,dp=1,minDist=8,param1=110,param2=12,minRadius=5,maxRadius=55);out=[];reports=[]
    if circles is None:return out,reports
    for u,v,r in circles[0]:
        x0=max(0,int(u-1.4*r-2));x1=min(gray.shape[1],int(u+1.4*r+3));y0=max(0,int(v-1.4*r-2));y1=min(gray.shape[0],int(v+1.4*r+3));yy,xx=np.nonzero(edges[y0:y1,x0:x1]);xx=xx+x0;yy=yy+y0;rho=np.hypot(xx-u,yy-v);angles=np.arctan2(yy-v,xx-u);keep=(rho>.7*r)&(rho<1.3*r);xx=xx[keep];yy=yy[keep];rho=rho[keep];angles=angles[keep];bins=np.floor((angles+np.pi)/(2*np.pi)*32).astype(int)%32;points=[]
        for index in range(32):
            choices=np.flatnonzero(bins==index)
            if not len(choices):continue
            k=choices[np.argmin(abs(rho[choices]-r))];points.append([int(xx[k]),int(yy[k])])
        coverage=len(points)/32;reports.append(dict(center_pixel=[float(u),float(v)],radius_pixels=float(r),angular_bin_coverage=coverage))
        if coverage>=.75:out.append(np.array(points,np.int32).reshape(-1,1,2))
    return out,reports
