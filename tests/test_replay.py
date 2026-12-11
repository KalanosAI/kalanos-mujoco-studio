from pathlib import Path
import json
import shutil

import mujoco
import numpy as np
import pytest

from kalanos_studio_replay import STATE, load_bundle

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "quickstart"


def test_portable_demo(tmp_path):
    bundle = tmp_path / "moved"
    shutil.copytree(EXAMPLE, bundle)
    model, states, meta = load_bundle(bundle)
    data = mujoco.MjData(model)
    out = np.empty(states.shape[1])
    for row in states:
        mujoco.mj_setState(model, data, row, STATE)
        mujoco.mj_forward(model, data)
        mujoco.mj_getState(model, data, out, STATE)
        np.testing.assert_array_equal(out, row)
    assert not np.array_equal(states[0], states[meta["step"]])
    assert meta["step"] == 17


@pytest.mark.parametrize("step", [-1, 25, True])
def test_wrong_step(tmp_path, step):
    bundle = tmp_path / "test"
    shutil.copytree(EXAMPLE, bundle)
    manifest = bundle / "finding.json"
    meta = json.loads(manifest.read_text())
    meta["step"] = step
    manifest.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="outside"):
        load_bundle(bundle)


@pytest.mark.parametrize("name", ["states.npz", "model.xml"])
def test_tampered_bundle(tmp_path, name):
    bundle = tmp_path / "test"
    shutil.copytree(EXAMPLE, bundle)
    with (bundle / name).open("ab") as handle:
        handle.write(b"modified")
    with pytest.raises(ValueError, match="do not match"):
        load_bundle(bundle)
