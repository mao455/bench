"""Locate a preregistered intervention in logged legal control decisions."""
def intervention_ticks(category,events_a,events_b):
    def first(events):
        if category=='full_ACT_recency_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='ACT_forecast_age_rule_changed'),None)
        if category=='full_measured_reference_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='ACT_measured_reference_choice' and (e.get('proposal_changed') or e.get('selected')=='checked_arm_brake')),None)
        if category=='full_held_reference_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='held_reference_new_command' and e.get('command_changed')),None)
        if category=='full_split_ownership_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='split_control_command' and e.get('command_changed')),None)
        if category=='full_contact_order_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='golf_thumb_sequence_prospective' and e.get('command_changed')),None)
        if category=='full_bilateral_feedback_pair':
            return next((e['tick'] for e in events if (e.get('skill_event')=='bilateral_feedback_prospective' and e.get('side')=='left' and e.get('command_changed')) or (e.get('skill_event')=='partner_activity_prospective' and e.get('parent_would_handoff') and e.get('deferred'))),None)
        if category=='full_finger_feedback_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='finger_feedback_prospective' and e.get('command_changed')),None)
        if category=='full_partner_activity_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='partner_activity_prospective' and e.get('parent_would_handoff') and e.get('deferred')),None)
        if category=='full_golf_lateral_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='golf_lateral_prospective' and e.get('command_changed')),None)
        if category=='full_sphere_route_pair':
            return next((e['tick'] for e in events if e.get('skill_event')=='sphere_route_prospective' and e.get('found')),None)
        if category=='full_capture_motion_pair':
            witness={e['tick']:e for e in events if e.get('skill_event')=='tennis_capture_motion_witness'}
            for e in events:
                if e.get('skill_event')!='tennis_trial_lift_observed':continue
                t=e['tick'];window=[witness.get(i,{}) for i in range(t-2,t+1)]
                if all(w.get('eligible') and not w.get('fixed_prior_gate') for w in window):return t
            return None
        return None
    known=category in ('full_ACT_recency_pair','full_measured_reference_pair','full_capture_motion_pair','full_sphere_route_pair','full_golf_lateral_pair','full_partner_activity_pair','full_finger_feedback_pair','full_bilateral_feedback_pair','full_contact_order_pair','full_split_ownership_pair','full_held_reference_pair')
    if not known:return None
    a,b=first(events_a),first(events_b)
    if a is None and b is None:return dict(reached=False,tick_a=None,tick_b=None,branch=category,scope='mechanism not reached; no causal-prefix pass inferred from first-ball handoff')
    # The unchanged parent is compared at the treatment decision index, not at
    # its earlier handoff event. This does not assert equal observation histories.
    return dict(reached=True,tick_a=a if a is not None else b,tick_b=b if b is not None else a,branch=category,scope='actual logged intervention; control aligned by decision index')
