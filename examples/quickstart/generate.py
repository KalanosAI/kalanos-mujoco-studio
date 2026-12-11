"""Generate the portable quickstart. No third-party assets or recordings."""
import hashlib
import json
from pathlib import Path

import numpy as np


def main():
    root = Path(__file__).resolve().parent
    hz = 20
    rows = np.arange(25, dtype=float)
    t = rows / hz
    # mjSTATE_FULLPHYSICS for this model = time, two qpos, two qvel.
    states = np.column_stack([t, 0.9 * t, 0.75 * t, np.full_like(t, .9),
                              np.full_like(t, .75)])
    archive = root / "states.npz"
    np.savez_compressed(archive, states=states)
    dig = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
    m = {"schema": "kalanos.studio.replay.v1", "model_sha256": dig("model.xml"),
         "states_sha256": dig("states.npz"), "episode": "synthetic_arm",
         "channel": "action_0", "step": 17, "hz": hz, "camera": "overview",
         "finding": "Example missing action", "context": "Synthetic example; no grader result",
         "row_provenance": "Predefined locator for the standalone replay demo."}
    (root / "finding.json").write_text(json.dumps(m, indent=2) + "\n")


if __name__ == "__main__":
    main()
