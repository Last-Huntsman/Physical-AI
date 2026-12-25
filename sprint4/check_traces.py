"""Check frame counts, action records and identical initial states and observations."""
import csv
from pathlib import Path
import numpy as np


def main():
    folder = Path(__file__).parent / "measurements"
    seeds = np.random.RandomState(2026).randint(0, 2**31, size=20)
    first = {}
    for key in ["best","last","small","expert"]:
        with (folder / f"{key}.csv").open() as f, np.load(folder / f"{key}.npz") as commands:
            trials = list(csv.DictReader(f))
            assert len(trials) == len(commands.files) == 20
            for i,trial in enumerate(trials,1):
                assert int(trial["seed"]) == seeds[i-1]
                init = trial["initial_state_sha256"],trial["initial_frame_sha256"]
                assert first.setdefault(i,init) == init
                steps = int(trial["steps"])
                assert steps+1 == int(trial["frames"])
                actions = commands[f"trial_{i:02}"]
                assert actions.shape == (steps,8) and np.isfinite(actions).all()
                if int(trial["success"]):
                    assert float(trial["end_distance_m"]) < 0.05 and trial["result"] == "success"
                else:
                    assert steps == 100 and trial["result"] != "success"
            print(key, len(trials), "verified")


if __name__ == "__main__":
    main()
