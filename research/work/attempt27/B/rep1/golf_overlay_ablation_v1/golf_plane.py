"""Observe once as before; preregistered cancellation of optional XY correction."""
import json
from golf_plane_impl import PlaneGolf as Parent
from b2d.lab.attempt27.golf_admission import admit
class PlaneGolf(Parent):
 def update(self,tick,rgb,anchor):
  observation=super().update(tick,rgb,anchor)
  selected,report=admit(tick,observation)
  if tick>=400:print(json.dumps(dict(skill_event='attempt27_golf_admission',tick=tick,**report)),flush=True)
  return selected
