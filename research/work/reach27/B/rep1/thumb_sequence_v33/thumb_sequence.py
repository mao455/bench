"""One early approach thumb delay; never reopen after opposing closure/lift."""
class ThumbSequence:
    def __init__(self):self.phase='waiting';self.low=None
    def update(self,height,opposing_closed,cycle_finished):
        if cycle_finished:self.phase='finished'
        if height is None:
            if self.phase=='delay':self.phase='finished'
            return dict(delay=False,phase=self.phase,reason='support_unknown')
        self.low=height if self.low is None else min(self.low,height)
        if self.phase=='waiting' and .04<height<.22:
            self.phase='finished' if opposing_closed else 'delay'
        if self.phase=='delay' and (opposing_closed or height>self.low+.02):self.phase='finished'
        return dict(delay=self.phase=='delay',phase=self.phase,reason='hold_thumb_open_until_opposing_closure_or_observed_lift' if self.phase=='delay' else 'parent_control')
