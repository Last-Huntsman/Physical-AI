"""Fresh PPO rollouts on matched resets. Reuse the compiled environment."""
import argparse
import csv
import hashlib
from pathlib import Path
import numpy as np
import torch
import jax
from inference import (ENV_NAME, apply_mjx_overrides_to_playground_cfg, registry,
                       build_runner, rollout_single_episode, default_torch_device)

RUNS = ("baseline", "max_iters_500", "box_target_strong", "qpos_strong", "box_target_zero")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("replay"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    device = default_torch_device(None)
    cfg = registry.get_default_config(ENV_NAME)
    apply_mjx_overrides_to_playground_cfg(cfg)
    env = registry.load(ENV_NAME, config=cfg)
    reset, step = jax.jit(env.reset), jax.jit(env.step)
    runner = None
    print(device, cfg.episode_length, env.dt, flush=True)
    for model in RUNS:
        iteration = 499 if model == "max_iters_500" else 1000
        file = Path("logs") / model / f"model_{iteration}.pt"
        print(file, hashlib.sha256(file.read_bytes()).hexdigest(), flush=True)
        if runner is None:
            runner = build_runner(str(file), device)
        else:
            runner.load(str(file), map_location=device)
        policy = runner.get_inference_policy(device=device)
        for sigma in ([0., .02] if model in RUNS[:2] else [0.]):
            key = model + ("_noise" if sigma else "")
            records = {"dt": np.asarray(env.dt)}
            wins = 0
            with (args.out / f"{key}.csv").open("x", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["trial","seed","sigma","noise_seed","steps","lift","success",
                                 "end_distance_m","reward_default","initial_state_sha256"])
                for i, seed in enumerate(range(142,152), 1):
                    torch.manual_seed(10000 + seed)
                    path, score, lifted, hit, error = rollout_single_episode(
                        env, policy, jax.random.PRNGKey(seed), cfg.episode_length,
                        isinstance(env.observation_size, dict), reset, step, obs_noise=sigma)
                    q = np.stack([np.asarray(s.data.qpos).reshape(-1) for s in path])
                    target = np.stack([np.asarray(s.data.mocap_pos).reshape(-1) for s in path])
                    vel = np.stack([np.asarray(s.data.qvel).reshape(-1) for s in path])
                    quat = np.stack([np.asarray(s.data.mocap_quat).reshape(-1) for s in path])
                    initial = np.concatenate((q[0],vel[0],target[0],quat[0]))
                    records[f"q_{i}"], records[f"targets_{i}"] = q, target
                    records[f"v_{i}"], records[f"quat_{i}"] = vel, quat
                    records[f"goal_{i}"] = np.asarray(path[-1].info["target_pos"]).reshape(-1)
                    assert np.isfinite(q).all() and np.isfinite(error)
                    writer.writerow([i, seed, sigma, 10000+seed, len(path)-1, int(lifted),
                                     int(hit), error, score, hashlib.sha256(initial.tobytes()).hexdigest()])
                    stream.flush()
                    wins += int(hit)
                    print(key, seed, int(hit), round(error,5), flush=True)
            np.savez_compressed(args.out / f"{key}.npz", **records)
            print(key, wins, "/ 10", flush=True)


if __name__ == "__main__":
    main()
