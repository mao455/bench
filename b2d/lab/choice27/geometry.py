from b2d.lab.reach27.geometry import Geometry, audit_episode
from .state import SP
from b2d.lab.core import LAB, write
if __name__ == '__main__':
    import sys
    run,ep=sys.argv[1],int(sys.argv[2])
    try:result=audit_episode(LAB/'runs'/run,ep)
    except Exception as e:result=dict(M='unknown',geometry='unknown',error=repr(e))
    write(SP/'geometry'/f'{run}_{ep}.json',result)
