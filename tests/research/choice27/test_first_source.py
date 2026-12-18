import copy
from b2d.lab.choice27.first_source_boundary import choose


def inputs():
    return ({'source': 'fresh_right_wrist', 'center': [.1, .2, .3], 'uncertainty': .025},
            {'source': 'triangulated_wrist_right_overhead', 'center': [.1, .2, .366], 'uncertainty': .022})


def test_source_conflict_keeps_only_continuous_known_radius_source():
    mono, tri = inputs()
    r = choose(mono, tri, [.1, .2, .303], 'descend')
    assert r['choice'] == 'monocular' and r['source_conflict']
    assert choose(mono, tri, [.1, .2, .4], 'descend')['choice'] == 'unknown'
    assert choose(mono, tri, None, 'descend')['choice'] == 'unknown'


def test_overlapping_sources_and_loaded_phases_preserve_priority():
    mono, tri = inputs()
    tri['center'] = [.1, .2, .33]
    assert choose(mono, tri, [.1, .2, .3], 'descend')['choice'] == 'original'
    for phase in ['close', 'test_lift', 'transport', 'observe']:
        assert choose(*inputs(), [.1, .2, .3], phase)['choice'] == 'original'


def test_future_outcomes_cannot_select_source():
    mono, tri = inputs()
    expected = choose(mono, tri, [.1, .2, .3], 'approach')
    other = copy.deepcopy(tri)
    other.update(future_score=1, future_native_center=[999, 999, 999], run='different')
    assert choose(mono, other, [.1, .2, .3], 'approach') == expected


def test_real_review_distinguishes_qualification_eligibility_from_zero_intervention():
    from b2d.lab.choice27.first_source_review import choose_next
    gate = {'pass': True, 'stage': 'first5'}
    assert choose_next(gate, True, False, 0) == 'first5_passed_but_source_unreached_compare_qualification_with_actual_failure_path'
    assert choose_next(gate, True, False, 1) == 'lock20_same_candidate_firstball_qualification'
    assert choose_next(gate, True, True, 1) == 'inspect_first400_joint_anomaly'
