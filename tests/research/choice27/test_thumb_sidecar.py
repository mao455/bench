import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from b2d.lab.choice27.service import ChoiceSession, SkillSession
from b2d.lab.core import lines


class ThumbSidecarTests(unittest.TestCase):
    def test_one_policy_call_logs_original_cutoff_before_reply(self):
        names=[f'right_finger{k}_joint{j}' for k in range(1,6) for j in [3,4]]
        original=np.full(len(names),.1);measured=original+.01;called=[]
        p=SimpleNamespace(downstream=False,preshape=SimpleNamespace(started=False),layout=SimpleNamespace(names=names),last_target=original.copy(),routes=SimpleNamespace(geometry=object()),choice27_raw_ACT_proposal=None)
        session=ChoiceSession.__new__(ChoiceSession);session.policy=p;session.tick=400;session.strict=True
        def parent_dispatch(this,request):
            called.append(this.tick);this.tick+=1;p.preshape.started=True;p.choice27_raw_ACT_proposal=np.full(len(names),.2);p.last_target=np.full(len(names),.3);return 'unchanged_rpc_reply'
        with tempfile.TemporaryDirectory() as d:
            session.run=Path(d);(session.run/'audit').mkdir()
            with patch.object(SkillSession,'dispatch',parent_dispatch),patch('b2d.lab.choice27.service.original.clean_packet',side_effect=lambda x,*args:x),patch('b2d.lab.choice27.service.Obs.from_remote',return_value=SimpleNamespace(q=measured)),patch('b2d.lab.choice27.service.thumb_forecast',return_value={'forecast_G':None}):
                result=session.dispatch({'command':'get_action_chunk','observation':{}})
                rows=lines(session.run/'audit/choice27_thumb_predictions.jsonl')
                self.assertEqual(result,'unchanged_rpc_reply');self.assertEqual(called,[400]);self.assertEqual(len(rows),1)
                self.assertEqual(rows[0]['input_cutoff_tick'],400)
                np.testing.assert_array_equal(rows[0]['last_issued'],original)
                np.testing.assert_array_equal(rows[0]['q_measured'],measured)
                session.dispatch({'command':'get_action_chunk','observation':{}})
                self.assertEqual(called,[400,401]);self.assertEqual(len(lines(session.run/'audit/choice27_thumb_predictions.jsonl')),1)


if __name__=='__main__':unittest.main()
