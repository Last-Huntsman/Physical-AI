"""Render the actual sampled states without running a policy again."""
import argparse
from pathlib import Path
import csv
import imageio.v2 as iio
from PIL import Image, ImageDraw
import mujoco
import numpy as np
from inference import registry, ENV_NAME, apply_mjx_overrides_to_playground_cfg


def render(folder, name, model, renderer):
    data = mujoco.MjData(model)
    with (folder / f"{name}.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10
    with np.load(folder / f"{name}.npz") as trace, iio.get_writer(
            str(folder/f"{name}.mp4"), fps=1/(5*float(trace["dt"])), codec="libx264",
            quality=8, ffmpeg_log_level="error", output_params=["-threads", "2"]) as out:
        for i,row in enumerate(rows,1):
            q, v = trace[f"q_{i}"], trace[f"v_{i}"]
            xyz, quat = trace[f"targets_{i}"], trace[f"quat_{i}"]
            goal = trace[f"goal_{i}"]
            assert len(q) == int(row["steps"])+1
            sampled = list(range(0,len(q),5))
            if sampled[-1] != len(q)-1:
                sampled.append(len(q)-1)
            for k in sampled:
                data.qpos[:] = q[k]
                data.qvel[:] = v[k]
                data.mocap_pos[:] = xyz[k].reshape(-1,3)
                data.mocap_quat[:] = quat[k].reshape(-1,4)
                mujoco.mj_forward(model,data)
                renderer.update_scene(data,camera=-1)
                panel = Image.new("RGB",(384,336),"#102336")
                panel.paste(Image.fromarray(renderer.render()),(0,24))
                pen = ImageDraw.Draw(panel)
                pen.text((10,6), f"PPO  /  {name}     TRIAL {i:02}/10",fill="#91ebd4")
                mm = float(np.linalg.norm(q[k,9:12]-goal))*1000
                label = f"seed {row['seed']}    step {k:03}    {mm:.1f} mm"
                if k == len(q)-1:
                    label += "    " + ("HIT" if int(row['success']) else "MISS")
                pen.text((10,318),label,fill="white")
                out.append_data(np.asarray(panel))
            print(name, i, len(sampled), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, default=Path("replay"))
    p.add_argument("names", nargs="*")
    args = p.parse_args()
    cfg = registry.get_default_config(ENV_NAME)
    apply_mjx_overrides_to_playground_cfg(cfg)
    model = registry.load(ENV_NAME,config=cfg).mj_model
    with mujoco.Renderer(model,height=288,width=384) as renderer:
        for name in args.names or sorted(f.stem for f in args.folder.glob("*.npz")):
            render(args.folder,name,model,renderer)
