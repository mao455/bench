"""One-parameter recency control; not a claimed complementary algorithm."""
from b2d.lab.act_adapter import OfficialACT
class Policy(OfficialACT):
    def __init__(self,layout=None):
        super().__init__(layout)
        self.native._model.temporal_agg_k=-.2
