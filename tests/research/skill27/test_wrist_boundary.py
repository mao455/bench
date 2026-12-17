"""Merged-color observations must recover image-dependent boundary proposals."""
import importlib.util
import numpy as np
import cv2
from b2d.lab.core import PROJECT

def test_boundary_recovers_merged_color_and_follows_image_translation():
    path=PROJECT/'research/work/skill27/B/rep1/edge_wrist_v42/vision.py'
    spec=importlib.util.spec_from_file_location('skill27_boundary_test',path)
    v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    rng=np.random.default_rng(83);hsv=np.zeros((480,640,3),np.uint8)
    hsv[:,:,0]=18;hsv[:,:,1]=220;hsv[:,:,2]=rng.integers(65,105,(480,640))
    K=np.array([[300.,0,320],[0,300.,240],[0,0,1]]);dist=np.zeros(4);rays=[]
    for shift in (-20,0,20):
        frame=hsv.copy();cv2.circle(frame,(320+shift,240),40,(18,220,215),-1)
        rgb=cv2.cvtColor(frame,cv2.COLOR_HSV2RGB)
        assert not v._color_circle_candidates(rgb,K,dist)
        candidates=v.circle_candidates(rgb,K,dist)
        matching=[c for c in candidates if np.linalg.norm(np.array(c[0][:2])-[320+shift,240])<8]
        assert matching
        rays.append(matching[0][1])
    assert rays[0][0]<rays[1][0]<rays[2][0]
    assert max(abs(ray[1]) for ray in rays)<.01
