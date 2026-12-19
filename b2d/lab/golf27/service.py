"""One clean RPC call and the independent controller's actual source report."""
import numpy as np
from b2d.lab import service as original
from b2d.lab.core import append
from b2d.control import Obs


class GolfSession(original.LabSession):
    def dispatch(self,request):
        if request['command']!='get_action_chunk':return super().dispatch(request)
        tick=self.tick
        obs=Obs.from_remote(original.clean_packet(request['observation'],self.strict))
        last=None if self.policy.last_target is None else self.policy.last_target.copy()
        result=super().dispatch(request)
        p=self.policy;report=dict(p.control_report)
        row=dict(tick=tick,episode=self.episode,names=list(p.layout.names),q=obs.q.tolist(),
            last_command=None if last is None else last.tolist(),issued=p.last_target.tolist(),
            controller=report,ACT_calls=0,layers=[dict(layer=report['owner'],command=p.last_target.tolist())])
        append(self.run/'audit/attempt27_layers.jsonl',row)
        append(self.run/'audit/golf27_layers.jsonl',dict(row,arrived=report['owner']=='independent_golf',
            changed_final_indices=report.get('changed_indices',[]),propagation='direct_controller_report'))
        return result


if __name__=='__main__':
    original.LabSession=GolfSession
    original.main()
