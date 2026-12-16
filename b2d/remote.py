"""Local Bench2Dex policy process. Uses the checked-out upstream RPC codec."""
import argparse
import json
import socket
import sys
import time
from pathlib import Path
import numpy as np
from b2d.control import Obs, JointLayout
from b2d.policies.custom import Policy


class Session:
    def __init__(self, policy, layout_path=None, expected_robot=None, expected_sha=None, probe_joint=None, trace=None):
        self.policy = policy
        self.layout_path = layout_path
        self.expected_robot = expected_robot
        self.expected_sha = expected_sha
        self.probe_joint = probe_joint
        self.trace = trace
        self.size = None
        self.ready = False

    def dispatch(self, request):
        command = request["command"]
        if command == "close":
            self.ready = False
            return None
        if command == "reset":
            # Keep evaluation seeds out of policy observations.
            if self.layout_path:
                spec = json.loads(Path(self.layout_path).read_text())
                if spec.get('robot_key') != self.expected_robot or spec.get('upstream_sha') != self.expected_sha:
                    raise ValueError('Runtime robot/SHA does not match launch manifest')
                layout = JointLayout.from_dict(spec)
                if self.probe_joint:
                    if spec['units'].get(self.probe_joint) != 'rad':
                        raise ValueError('Probe requires a rotational joint')
                    from b2d.policies.probe import Probe
                    self.policy = Probe(layout, self.probe_joint)
                else:
                    self.policy.layout = layout
            self.policy.reset()
            self.size = None
            self.ready = True
            return None
        if not self.ready or command not in ("get_action_chunk", "update_after_action"):
            raise ValueError(f"Invalid command or missing reset: {command}")
        obs = Obs.from_remote(request["observation"])
        if self.size is None:
            self.size = obs.q.size
        if obs.q.size != self.size:
            raise ValueError("Joint count changed inside the episode")
        self.policy.observe(obs)
        if command == "update_after_action":
            return None
        chunk = np.asarray(self.policy.act(obs), dtype=np.float32)
        if chunk.ndim != 2 or not len(chunk) or chunk.shape[1] != self.size or not np.isfinite(chunk).all():
            raise ValueError(f"Expected finite [K,{self.size}], got {chunk.shape}")
        if self.policy.layout is not None:
            layout = self.policy.layout
            if len(layout.names) != self.size or np.any(chunk < layout.lower) or np.any(chunk > layout.upper):
                raise ValueError("Joint layout or range violation")
        self.policy.last_target = chunk[-1].copy()
        if self.trace:
            with Path(self.trace).open('a') as stream:
                stream.write(json.dumps({'time_monotonic': time.monotonic(), 'observation_index': self.policy.t,
                    'qpos': obs.q.tolist(), 'action': chunk.tolist(), 'cameras': list(obs.rgb)})+'\n')
        return chunk


def serve_connection(conn, codec, session):
    while True:
        request = codec.recv_message(conn)
        if request is None:
            return
        try:
            result = session.dispatch(request)
        except Exception as error:
            codec.send_message(conn, {"error": str(error)})
            raise
        codec.send_message(conn, {"result": result})
        if request["command"] == "close":
            return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--layout", type=Path)
    parser.add_argument("--runtime-layout", type=Path)
    parser.add_argument("--expected-robot")
    parser.add_argument("--expected-sha")
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--probe-joint", help="Sim-only, verified revolute joint in free space")
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()
    root = args.upstream.resolve()
    if not (root / "script/policy_rpc.py").is_file():
        parser.error("Use the root of a trusted Bench2Dex checkout")
    sys.path.insert(0, str(root))
    from script import policy_rpc
    if Path(policy_rpc.__file__).resolve() != (root / "script/policy_rpc.py").resolve():
        raise RuntimeError("Unexpected RPC module")
    layout = JointLayout.from_dict(json.loads(args.layout.read_text())) if args.layout else None
    if args.probe_joint and not args.runtime_layout:
        from b2d.policies.probe import Probe
        policy = Probe(layout, args.probe_joint)
    else:
        policy = Policy(layout)
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", args.port))
        sock.listen(1)
        print(f"READY 127.0.0.1:{args.port} (one evaluator connection)", flush=True)
        conn, _ = sock.accept()
        with conn:
            serve_connection(conn, policy_rpc, Session(policy, args.runtime_layout, args.expected_robot, args.expected_sha, args.probe_joint, args.trace))


if __name__ == "__main__":
    main()
