"""Run this separately in a trusted upstream checkout with the actual codec."""
import sys
from pathlib import Path
import socket
from concurrent.futures import ThreadPoolExecutor
import numpy as np

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(root))
from script import policy_rpc as rpc
from b2d.remote import serve_connection, Session
from b2d.policies.custom import Policy

assert Path(rpc.__file__).resolve() == (root / "script/policy_rpc.py").resolve()

def obs(v):
    return {"language": "test", "observation": {"cam_wrist_left": {
        "rgb": np.zeros((8,8,3), np.uint8)}},
        "joint_action": {"qpos": np.full(4, v, np.float32)}}

def worker(listener):
    conn, _ = listener.accept()
    with conn:
        conn.settimeout(10)
        serve_connection(conn, rpc, Session(Policy()))

with socket.socket() as listener, ThreadPoolExecutor(max_workers=1) as pool:
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(10)
    done = pool.submit(worker, listener)
    client = rpc.RemotePolicyClient(*listener.getsockname())
    try:
        client.reset_model(seed=4)
        np.testing.assert_array_equal(client.get_action(obs(.5)), [[.5]*4])
        client.update_obs(obs(-.25))
        np.testing.assert_array_equal(client.get_action(obs(.75)), [[.5]*4])
        client.reset_model(seed=5)
        np.testing.assert_array_equal(client.get_action(obs(-.5)), [[-.5]*4])
    finally:
        client.close()
    done.result(timeout=12)
print("Official client and codec passed a local one-connection test without Isaac.")
