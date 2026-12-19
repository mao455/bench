"""Explicit ablation of optional planar feedback, not a new identity estimator."""
def admit(tick,observation):
 active=tick>=400
 report=dict(decision='ablate_optional_golf_correction' if active else 'retain_parent_prefix',observation_removed=active and observation is not None,source=None if observation is None else observation.get('source'),age_ticks=None if observation is None else observation.get('age_ticks'),center=None if observation is None else observation['center'].tolist(),scope='remove an optional unverified visual correction; ACT and all inherited hard protections remain; useful observations may also be lost')
 return (None if active else observation),report
