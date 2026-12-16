"""Extend observed geometric contact skill to the left-hand green sphere.
Both skills are triggered by current RGB geometry and measured q; no official
stage, episode number, run path, score, or fixed scene position is consumed.
"""
from tracker import Policy as Orange
from left_contact import LeftPolicy
class Policy(Orange):
 def __init__(self,layout=None):
  super().__init__(layout);self.left_skill=LeftPolicy(self.robot,self.calibration)
 def reset(self):
  super().reset()
  if hasattr(self,'left_skill'):self.left_skill.reset()
 def modify(self,obs,reference):
  target=super().modify(obs,reference);self.left_skill.layout=self.layout;self.left_skill.t=self.t
  return self.left_skill.modify(obs,target)
