"""Live page adds the tighter stop without changing the authorization ledger."""
from datetime import datetime
from zoneinfo import ZoneInfo
from b2d.lab.core import read
from .state import SP,budget
from .stop_policy import constrain
from .current_v3 import update as previous

def update(note=None):
    bound=constrain(budget());when=datetime.fromtimestamp(bound['deadline'],ZoneInfo('Asia/Shanghai')).isoformat()
    extra=f'本次更紧截止：仿真最晚{when}终止；原授权起点/截止不变。新单局上限{bound["per_run_seconds"]}秒，剩余仿真窗口{max(0,bound["remaining_wall_s"]):.0f}秒。恢复必须用 `.envs/policy/bin/python -m b2d.lab.golf27.auto_v3 resume`；auto_v2不包含本次午夜截止约束。'
    direct=SP/'preload_audits/G010_review_v2.json'
    if direct.exists():
        r=read(direct);extra+=' H010直接预加载判决：'+str(r['discrimination'])+'；原共同段审查保留。'
    return previous(extra+('\n\n'+note if note else ''))
