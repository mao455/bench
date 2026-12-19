"""Cross-view sphere identity with physical camera and surrounding-support tests."""
from raised_identity_v3 import Observer as Parent
from surface_isolation import filter_candidates

class Observer(Parent):
    def observe(self,obs,geometry,names,tick,radius=.021):
        candidates,report=super().observe(obs,geometry,names,tick,radius)
        return filter_candidates(candidates,report,self.surface.last_surface)
