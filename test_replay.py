"""Check input validation and exact restore for every state in a prepared bundle."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import mujoco
import numpy as np

from kalanos_studio_replay import load_bundle, STATE

path = Path(sys.argv[1])
model, states, meta = load_bundle(path)
data = mujoco.MjData(model)
out = np.empty(states.shape[1])
for row in states:
    mujoco.mj_setState(model, data, row, STATE)
    mujoco.mj_forward(model, data)
    mujoco.mj_getState(model, data, out, STATE)
    np.testing.assert_array_equal(out, row)
assert not np.array_equal(states[0, 1:1 + model.nq], states[meta["step"], 1:1 + model.nq])
with tempfile.TemporaryDirectory() as temp:
    target = Path(temp)
    for file in ("model.xml", "states.npz", "finding.json"):
        shutil.copyfile(path / file, target / file)
    for bad_step in (-1, len(states), True):
        bad = dict(meta, step=bad_step)
        (target / "finding.json").write_text(json.dumps(bad))
        try:
            load_bundle(target)
        except ValueError as e:
            assert "outside" in str(e)
        else:
            raise AssertionError("Invalid target accepted")
    (target / "finding.json").write_text(json.dumps(meta))
    with (target / "states.npz").open("ab") as f:
        f.write(b"modified")
    try:
        load_bundle(target)
    except ValueError as e:
        assert "do not match" in str(e)
    else:
        raise AssertionError("Modified state archive accepted")
print(f"Passed: {len(states)} exact restorations in MuJoCo {mujoco.__version__}; four rejection tests.")
