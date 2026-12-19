"""Compatibility CLI; all active serial execution uses auto_v3."""
from .auto_v3 import resume, worker_free

if __name__ == '__main__':
    from .auto_v3 import main
    main()
