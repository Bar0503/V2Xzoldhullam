import importlib.util
import sys
from pathlib import Path

from v2x_glosa.advisor import shift_windows
from v2x_glosa.glosa import GreenWindow
from v2x_glosa.v2x import MessageChannel

REPO = Path(__file__).resolve().parents[1]


def load_run_batch():
    spec = importlib.util.spec_from_file_location("run_batch", REPO / "experiments" / "run_batch.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_batch"] = module
    spec.loader.exec_module(module)
    return module


def test_message_channel_loss_rate_and_determinism() -> None:
    def draws(seed: int) -> list[bool]:
        channel = MessageChannel(packet_loss=0.2, delay_s=0.0, seed=seed)
        return [channel.delivered() for _ in range(5000)]

    assert draws(7) == draws(7)
    assert 0.77 < sum(draws(7)) / 5000 < 0.83
    lossless = MessageChannel(packet_loss=0.0, delay_s=0.0, seed=1)
    assert all(lossless.delivered() for _ in range(100))


def test_shift_windows_models_naive_receiver() -> None:
    windows = [GreenWindow(0.0, 10.0), GreenWindow(46.0, 76.0)]
    assert shift_windows(windows, 0.0) == windows
    assert shift_windows(windows, 2.0) == [GreenWindow(2.0, 12.0), GreenWindow(48.0, 78.0)]


def test_expand_matrix_and_labels() -> None:
    rb = load_run_batch()
    experiments = {
        "seeds": [1, 2],
        "fcd_runs": [{"scenario": "S1", "penetration": 1.0, "seed": 1}],
        "scenarios": {
            "S1": {"penetration": [0.5, 1.0]},
            "S3": {"penetration": [1.0], "packet_loss": [0.0, 0.2], "delay_steps": [0, 2]},
        },
    }
    jobs = rb.expand(experiments, only=None)
    assert len(jobs) == 2 * 2 + 4 * 2
    assert {j.variant for j in jobs if j.scenario == "S3"} == {
        "p1.00_loss0.00_d0",
        "p1.00_loss0.00_d2",
        "p1.00_loss0.20_d0",
        "p1.00_loss0.20_d2",
    }
    fcd = [(j.scenario, j.variant, j.seed) for j in jobs if j.fcd]
    assert fcd == [("S1", "p1.00", 1)]
    assert len(rb.expand(experiments, only=["S1"])) == 4
