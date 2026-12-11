"""Local, read-only MuJoCo Studio audit replay. Tested API: MuJoCo 4.1.0."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import logging
from pathlib import Path
import time

import mujoco
import numpy as np
from mujoco.studio import launch_web, messages, plugin, viewer_protocol
from mujoco.studio.dear_imgui import dear_imgui as imgui

LOG = logging.getLogger(__name__)
STATE = int(mujoco.mjtState.mjSTATE_FULLPHYSICS)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load_bundle(path):
    meta = json.loads((path / "finding.json").read_text())
    if meta.get("schema") != "kalanos.studio.replay.v1":
        raise ValueError("Unrecognized replay manifest")
    for key in ("episode", "channel", "finding", "context"):
        if not isinstance(meta.get(key), str) or not meta[key]:
            raise ValueError(f"Missing replay metadata: {key}")
    xml, npz = path / "model.xml", path / "states.npz"
    if digest(xml) != meta["model_sha256"] or digest(npz) != meta["states_sha256"]:
        raise ValueError("Model or saved states do not match this replay manifest")
    model = mujoco.MjModel.from_xml_path(str(xml))
    with np.load(npz, allow_pickle=False) as f:
        states = np.asarray(f["states"], dtype=np.float64, order="C")
    if (states.ndim != 2 or states.shape[1] != mujoco.mj_stateSize(model, STATE)
            or not np.isfinite(states).all()):
        raise ValueError("Invalid states for this model")
    if type(meta["step"]) is not int or not 0 <= meta["step"] < len(states):
        raise ValueError("Finding is outside the saved recording")
    if type(meta["hz"]) not in (float, int) or not np.isfinite(meta["hz"]) or meta["hz"] <= 0:
        raise ValueError("Invalid declared replay rate")
    states.flags.writeable = False
    return model, states, meta


@dataclass(frozen=True)
class Seek(messages.Event):
    step: int


@dataclass(frozen=True)
class RenderedTarget(messages.Event):
    step: int


class RecordedStates(plugin.SimPlugin):
    def __init__(self, model, states):
        self.expected_model = model
        self.states = states

    def apply(self, data, step):
        if not 0 <= step < len(self.states):
            return False
        if self.handle.model is not self.expected_model:
            return False
        mujoco.mj_setState(self.expected_model, data, self.states[step], STATE)
        mujoco.mj_forward(self.expected_model, data)
        readback = np.empty(self.states.shape[1], dtype=np.float64)
        mujoco.mj_getState(self.expected_model, data, readback, STATE)
        if not np.array_equal(readback, self.states[step]):
            raise RuntimeError("Restored state differs from the recorded state")
        self.handle.send_to_viewer(RenderedTarget(step))
        return True

    @messages.handler
    def initial_pose(self, event: messages.PostModelEvent):
        self.apply(event.data, 0)

    @messages.handler
    def seek(self, event: Seek):
        self.apply(self.handle.data, event.step)

    @messages.handler
    def prevent_model_swap(self, event: messages.LoadModelEvent):
        # A new model cannot be assumed compatible with an audited state vector.
        return True

    @messages.handler
    def idle(self, event: messages.StepEvent):
        # No physics or control inputs run in this viewer.
        time.sleep(1 / 120)
        return True


class FindingsPanel(plugin.ViewerPlugin):
    def __init__(self, states, meta, qpos_count):
        self.states, self.meta = states, meta
        self.nq = qpos_count
        self.target = self.visible_step = None

    @messages.handler
    def frame_camera(self, event: messages.PostModelEvent):
        camera_name = self.meta.get("camera")
        if not camera_name:
            return
        camera_id = mujoco.mj_name2id(event.model, mujoco.mjtObj.mjOBJ_CAMERA, camera_name)
        if camera_id < 0:
            LOG.warning("Recorded camera %r is unavailable; using the Studio view", camera_name)
            return
        self.viewer.camera.fixedcamid = camera_id
        self.viewer.camera.type = int(mujoco.mjtCamera.mjCAMERA_FIXED)

    @messages.handler
    def acknowledge(self, event: RenderedTarget):
        self.target = event.step

    @messages.handler
    def update_visible_pose(self, event: messages.UpdateEvent):
        data = self.viewer.data
        if self.target is None or data is None:
            return
        step = self.target
        if np.array_equal(data.qpos, self.states[step, 1:1 + self.nq]):
            self.target = None
            self.visible_step = step
            print(f"Studio displayed {self.meta['episode']} step {step}; qpos matches recording", flush=True)

    @messages.handler
    def draw(self, event: messages.BuildGuiEvent):
        imgui.SetNextWindowPos((28, 28), imgui.Cond.FirstUseEver)
        imgui.SetNextWindowSize((329, 227), imgui.Cond.FirstUseEver)
        if imgui.Begin("Kalanos | Recording Audit"):
            m = self.meta
            imgui.TextUnformatted(m["context"])
            imgui.Separator()
            imgui.TextUnformatted(m["finding"])
            imgui.TextUnformatted(f"{m['episode']}  /  {m['channel']}")
            imgui.TextUnformatted(f"Recorded step {m['step']}  /  {m['step'] / m['hz']:.2f} s nominal")
            imgui.Spacing()
            if imgui.Button("Jump to finding"):
                self.viewer.send_to_sim(Seek(m["step"]))
            imgui.SameLine()
            if imgui.Button("Back to start"):
                self.viewer.send_to_sim(Seek(0))
            imgui.Spacing()
            if self.visible_step is not None:
                imgui.TextUnformatted(f"Paused at saved step {self.visible_step}")
            imgui.TextUnformatted("Read-only replay. No actions executed.")
        imgui.End()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("--port", type=int, default=8768)
    args = p.parse_args()
    model, states, meta = load_bundle(args.bundle.resolve())
    launch_web.run(
        viewer_protocol.ViewerConfig(title="Kalanos | MuJoCo Studio Replay", gfx="web",
                                   private=True, http_port=args.port),
        model=model,
        plugins=[FindingsPanel(states, meta, model.nq), RecordedStates(model, states)],
    )


if __name__ == "__main__":
    main()
