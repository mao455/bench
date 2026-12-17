"""Inherited clean RPC service plus prebranch observation capture for paired audit."""
from pathlib import Path
import numpy as np
from b2d.lab import service as original
from b2d.control import Obs
class DomainSession(original.LabSession):
 def dispatch(self,request):
  if request['command']=='reset':self.saved_branch=False
  result=super().dispatch(request)
  if request['command']=='get_action_chunk' and self.run:
   branch=getattr(self.policy,'branch',None)
   marked=getattr(self.policy,'marked',False)
   if (branch or marked) and not getattr(self,'saved_branch',False):
    obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict));out=self.run/'audit/branch_observations';out.mkdir(exist_ok=True)
    np.savez_compressed(out/f'{self.episode}_{self.tick}.npz',q=obs.q,**obs.rgb)
    self.saved_branch=True
  return result
if __name__=='__main__':
 original.LabSession=DomainSession;original.main()
