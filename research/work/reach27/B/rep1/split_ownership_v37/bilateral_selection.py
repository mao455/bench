"""Do not alter a parent's finger command when selecting arm feedback."""
import numpy as np
def arm_only(layout,nominal,checked):
    if checked is None:return False
    arms={layout.names.index(n) for group in ('right_arm','left_arm') for n in layout.groups[group]}
    fingers=[i for i in range(len(layout.names)) if i not in arms]
    return bool(np.array_equal(checked[fingers],nominal[fingers]))
