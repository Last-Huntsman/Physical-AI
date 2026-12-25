"""Seed-paired short-horizon benchmark. Run from sprint4 in the Practice 3 image."""
import argparse
import csv
import hashlib
from pathlib import Path

import imageio.v2 as iio
import numpy as np
from PIL import Image, ImageDraw
import torch

from inference import load_bc_policy, load_rl_policy, run_episode_bc, run_episode_rl
from env import PandaPickCubeEnv

WEIGHTS = {
    "small": "logs/bc_1k/checkpoints/best.pt",
    "best": "logs/bc_10k/checkpoints/best.pt",
    "last": "logs/bc_10k/checkpoints/last.pt",
    "expert": "checkpoints/rl_expert.pt",
}


class Recorder(PandaPickCubeEnv):
    def reset(self, seed=None):
        obs = super().reset(seed=seed)
        self.frames = [obs.copy()]
        self.commands = []
        self.initial = self.get_privileged_state()
        return obs

    def step(self, action):
        self.commands.append(action.copy())
        obs, solved, done = super().step(action)
        self.frames.append(obs.copy())
        return obs, solved, done


def record(writer, env, model, number, outcome):
    for step, frame in enumerate(env.frames):
        panel = Image.new("RGB", (336, 384), "#102336")
        panel.paste(Image.fromarray(frame).resize((336, 336), Image.NEAREST), (0, 24))
        pen = ImageDraw.Draw(panel)
        pen.text((10, 6), f"PANDA  /  {model.upper()}       TRIAL {number:02d}/20", fill="#91ebd4")
        label = f"{step:03d} / 100       {step * 0.05:4.2f} s"
        if step == len(env.frames) - 1:
            label += "    " + ("HIT" if outcome else "TIME LIMIT")
        pen.text((10, 366), label, fill="#ffffff")
        writer.append_data(np.asarray(panel))


def run(name, out):
    out.mkdir(exist_ok=True, parents=True)
    file = Path(WEIGHTS[name])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(name, device, file, hashlib.sha256(file.read_bytes()).hexdigest(), flush=True)
    load, rollout = (load_rl_policy, run_episode_rl) if name == "expert" else (load_bc_policy, run_episode_bc)
    policy = load(str(file), device)
    rng = np.random.RandomState(2026)
    env = Recorder()
    env.episode_length = 100
    n_ok = 0
    trace = {}
    try:
        with (out / f"{name}.csv").open("x", newline="") as f, iio.get_writer(
                str(out / f"{name}.mp4"), fps=20, codec="libx264", quality=8,
                ffmpeg_log_level="error", output_params=["-threads", "2"]) as video:
            table = csv.writer(f)
            table.writerow(["trial","seed","success","steps","end_distance_m","result",
                            "initial_state_sha256","initial_frame_sha256","frames"])
            for i in range(1,21):
                seed = int(rng.randint(0, 2**31))
                ok, steps = rollout(env, policy, device, seed)
                n_ok += int(ok)
                pos = env.data.xpos[env._cube_body_id]
                goal = env.model.body_pos[env._target_body_id]
                result = env.get_rollout_diagnostic()
                assert len(env.frames) == steps + 1 and len(env.commands) == steps
                record(video, env, name, i, ok)
                table.writerow([i, seed, int(ok), steps, float(np.linalg.norm(pos-goal)), result,
                                hashlib.sha256(env.initial.tobytes()).hexdigest(),
                                hashlib.sha256(env.frames[0].tobytes()).hexdigest(), len(env.frames)])
                trace[f"trial_{i:02}"] = np.stack(env.commands)
                f.flush()
                print(i, seed, steps, result, flush=True)
    finally:
        env.close()
    np.savez_compressed(out / f"{name}.npz", **trace)
    print(f"SR@100 = {n_ok}/20", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("models", nargs="+", choices=list(WEIGHTS))
    p.add_argument("--out", type=Path, default=Path("replay"))
    args = p.parse_args()
    for model in args.models:
        run(model, args.out)
