from b2d.lab.choice27.preopen_boundary import verdict


def test_requires_three_current_valid_commands():
    count=0
    for _ in range(2):
        result=verdict(True,True,True,count);count=result['confirmation_count'];assert not result['next_align']
    assert verdict(True,True,True,count)['next_align']
    assert verdict(True,True,False,count)['confirmation_count']==0


def test_current_measured_obstruction_and_unsettled_fingers_are_not_bypassed():
    assert not verdict(True,False,True,2)['eligible']
    assert not verdict(False,True,True,2)['eligible']
