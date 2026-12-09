"""Robustness perturbations (docs/ROBUSTNESS_PROTOCOL.md), tested on synthetic images only."""

import random

import numpy as np
import pytest
import torch
from PIL import Image

from src.evaluation.perturbations import (
    PROTOCOL_CONDITIONS,
    Perturbation,
    add_gaussian_noise,
    adjust_brightness,
    cap_longest_edge,
    image_identifier,
    parse_perturbation,
    per_image_seed,
)


def synthetic(w, h, seed=0):
    """Deterministic RGB test image with structure (gradients plus texture)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.stack([xx * 255 // max(1, w - 1), yy * 255 // max(1, h - 1), (xx + yy) % 256], axis=-1)
    texture = rng.integers(0, 40, size=(h, w, 3))
    return Image.fromarray(np.clip(base + texture, 0, 255).astype(np.uint8))


def pixels(image):
    return np.asarray(image).copy()


ALL_SPECS = sorted(set(PROTOCOL_CONDITIONS.values()))


# --- protocol grid -------------------------------------------------------------------------


def test_protocol_grid_has_the_15_fixed_conditions():
    assert len(PROTOCOL_CONDITIONS) == 15
    assert PROTOCOL_CONDITIONS["clean"] == "none"
    for condition, spec in PROTOCOL_CONDITIONS.items():
        assert parse_perturbation(spec).spec == spec, condition


# --- determinism ---------------------------------------------------------------------------


@pytest.mark.parametrize("spec", ALL_SPECS)
def test_fixed_image_and_seed_give_identical_output(spec):
    image = synthetic(97, 61, seed=3)
    a = parse_perturbation(spec, seed=42)(image)
    b = parse_perturbation(spec, seed=42)(image.copy())
    assert a.mode == "RGB" and b.mode == "RGB"
    assert np.array_equal(pixels(a), pixels(b))


def test_noise_seed_is_a_stable_hash_not_python_hash():
    image = synthetic(16, 16, seed=1)
    image_id = image_identifier(image)
    assert image_id == image_identifier(synthetic(16, 16, seed=1))
    # Golden value: fails if the protocol's seed derivation is changed.
    assert per_image_seed("0" * 64, 42) == 18378781715601120455
    assert per_image_seed(image_id, 42) == per_image_seed(image_id, 42)
    assert per_image_seed(image_id, 42) != per_image_seed(image_id, 43)
    assert 0 <= per_image_seed(image_id, 42) < 2**64


def test_noise_differs_between_seeds_and_images():
    image = synthetic(32, 32, seed=5)
    assert not np.array_equal(pixels(add_gaussian_noise(image, 0.05, 42)), pixels(add_gaussian_noise(image, 0.05, 43)))
    other = synthetic(32, 32, seed=6)
    delta_a = pixels(add_gaussian_noise(image, 0.05, 42)).astype(int) - pixels(image)
    delta_b = pixels(add_gaussian_noise(other, 0.05, 42)).astype(int) - pixels(other)
    assert not np.array_equal(delta_a, delta_b)


def test_noise_is_independent_of_processing_order():
    images = [synthetic(40 + i, 30 + i, seed=i) for i in range(8)]
    noise = Perturbation("noise", 0.03, seed=42)
    forward = [pixels(noise(img)) for img in images]
    backward = [pixels(noise(img)) for img in reversed(images)][::-1]
    order = list(range(len(images)))
    random.Random(0).shuffle(order)
    shuffled = {i: pixels(noise(images[i])) for i in order}
    for i in range(len(images)):
        assert np.array_equal(forward[i], backward[i])
        assert np.array_equal(forward[i], shuffled[i])


def test_noise_statistics_match_definition():
    flat = Image.fromarray(np.full((128, 128, 3), 128, np.uint8))
    out = pixels(add_gaussian_noise(flat, 0.03, 42)).astype(float) / 255.0
    assert abs(out.std() - 0.03) < 0.003
    assert abs(out.mean() - 128 / 255) < 0.002
    # Clipping keeps values in range at the extremes.
    white = Image.fromarray(np.full((16, 16, 3), 255, np.uint8))
    assert pixels(add_gaussian_noise(white, 0.05, 42)).max() == 255


# --- definitions ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("size", "cap", "expected"),
    [
        ((500, 375), 256, (256, 192)),  # landscape: 375*256/500 = 192
        ((375, 500), 256, (192, 256)),  # portrait keeps orientation
        ((500, 333), 128, (128, 85)),  # 85.248 -> 85
        ((1024, 1024), 64, (64, 64)),
        ((1000, 3), 64, (64, 1)),  # never below 1 px
        ((256, 256), 256, (256, 256)),  # equal to the cap: unchanged
        ((128, 96), 256, (128, 96)),  # smaller: never upscaled
    ],
)
def test_resize_caps_longest_edge_preserves_aspect_and_never_upscales(size, cap, expected):
    image = synthetic(*size)
    out = cap_longest_edge(image, cap)
    assert out.size == expected
    w, h = size
    if max(w, h) <= cap:
        assert np.array_equal(pixels(out), pixels(image))
    else:
        # The long edge is exactly the cap; the short edge is the exact scaled value rounded
        # (within half a pixel), or 1 px if that would be smaller.
        exact_short = min(w, h) * cap / max(w, h)
        assert max(out.size) == cap
        assert abs(min(out.size) - exact_short) <= 0.5 or min(out.size) == 1
        assert (out.size[0] >= out.size[1]) == (w >= h)


def test_brightness_multiplies_rounds_half_to_even_and_clips():
    values = np.array([[[200, 101, 5], [0, 255, 10]]], np.uint8)
    image = Image.fromarray(values)
    up = pixels(adjust_brightness(image, 1.3))
    down = pixels(adjust_brightness(image, 0.7))
    assert up.tolist() == [[[255, 131, 6], [0, 255, 13]]]  # 260 clipped, 131.3, 6.5 -> 6, 13
    assert down.tolist() == [[[140, 71, 4], [0, 178, 7]]]  # 70.7 -> 71, 3.5 -> 4, 178.5 -> 178


@pytest.mark.parametrize("spec", ["jpeg:50", "blur:2.0"])
def test_jpeg_and_blur_change_pixels_but_keep_size(spec):
    image = synthetic(96, 64, seed=2)
    out = parse_perturbation(spec)(image)
    assert out.size == image.size and out.mode == "RGB"
    assert not np.array_equal(pixels(out), pixels(image))


def test_clean_control_is_identity():
    image = synthetic(50, 40, seed=4)
    out = parse_perturbation("none")(image)
    assert out is not image and np.array_equal(pixels(out), pixels(image))


# --- validation ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "spec",
    [
        "",
        "jpeg",
        "jpeg:",
        "jpeg:abc",
        "jpeg:0",
        "jpeg:96",
        "jpeg:90.5",
        "resize:0",
        "resize:12.5",
        "resize:-64",
        "blur:0",
        "blur:-1",
        "noise:0",
        "noise:nan",
        "noise:inf",
        "brightness:0",
        "brightness:-0.7",
        "contrast:1.2",
        "none:1",
    ],
)
def test_invalid_specs_fail_clearly(spec):
    with pytest.raises(ValueError):
        parse_perturbation(spec)


def test_non_rgb_input_is_rejected():
    with pytest.raises(TypeError, match="RGB"):
        Perturbation("blur", 1.0)(Image.new("L", (8, 8)))


# --- originals untouched -------------------------------------------------------------------


@pytest.mark.parametrize("spec", ALL_SPECS)
def test_original_image_is_not_modified(spec):
    image = synthetic(70, 45, seed=7)
    before = image.tobytes()
    parse_perturbation(spec)(image)
    assert image.tobytes() == before and image.size == (70, 45) and image.mode == "RGB"


# --- dataset integration (needs the research loader's dependencies) ------------------------


@pytest.fixture
def tiny_dataset_module():
    pytest.importorskip("sklearn")
    pytest.importorskip("datasets")  # research loader dependency; absent from the CI image
    from src.datasets import tiny_genimage

    return tiny_genimage


def _rows():
    return [
        {"image": synthetic(300, 200, seed=10), "label": 0, "generator": 0},
        {"image": synthetic(128, 128, seed=11), "label": 1, "generator": 2},
        {"image": synthetic(512, 512, seed=12), "label": 1, "generator": 8},
    ]


def test_default_path_matches_existing_preprocessing(tiny_dataset_module):
    rows = _rows()
    default = tiny_dataset_module.TinyGenImageTorchDataset(rows, train=False)
    clean = tiny_dataset_module.TinyGenImageTorchDataset(rows, train=False, perturbation=parse_perturbation("none"))
    reference = tiny_dataset_module.image_transform(train=False, image_size=224)
    for i, row in enumerate(rows):
        expected = reference(row["image"].convert("RGB"))
        assert torch.equal(default[i]["image"], expected)
        assert torch.equal(clean[i]["image"], expected)


def test_labels_generators_and_source_rows_are_unchanged(tiny_dataset_module):
    rows = _rows()
    before = [(r["image"].tobytes(), r["label"], r["generator"]) for r in rows]
    ds = tiny_dataset_module.TinyGenImageTorchDataset(rows, train=False, perturbation=parse_perturbation("noise:0.05"))
    for i, row in enumerate(rows):
        sample = ds[i]
        assert int(sample["label"]) == row["label"]
        assert int(sample["generator"]) == row["generator"]
    assert [(r["image"].tobytes(), r["label"], r["generator"]) for r in rows] == before


def test_batching_and_workers_do_not_change_noisy_inputs(tiny_dataset_module):
    from torch.utils.data import DataLoader

    rows = _rows() * 2
    ds = tiny_dataset_module.TinyGenImageTorchDataset(rows, train=False, perturbation=parse_perturbation("noise:0.03"))
    one = torch.cat([b["image"] for b in DataLoader(ds, batch_size=1)])
    three = torch.cat([b["image"] for b in DataLoader(ds, batch_size=3)])
    workers = torch.cat([b["image"] for b in DataLoader(ds, batch_size=2, num_workers=2)])
    assert torch.equal(one, three) and torch.equal(one, workers)


# --- evaluator CLI -------------------------------------------------------------------------


@pytest.fixture
def evaluator():
    pytest.importorskip("sklearn")
    pytest.importorskip("datasets")  # research loader dependency; absent from the CI image
    from src.evaluation import evaluate_detector

    return evaluate_detector


def test_cli_rejects_invalid_perturbation(evaluator, monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        ["evaluate_detector", "--model", "deit_tiny", "--checkpoint", "x.pt", "--perturbation", "jpeg:0"],
    )
    with pytest.raises(SystemExit):
        evaluator.parse_args()
    assert "--perturbation" in capsys.readouterr().err


def test_cli_default_has_no_perturbation(evaluator, monkeypatch):
    monkeypatch.setattr("sys.argv", ["evaluate_detector", "--model", "deit_tiny", "--checkpoint", "x.pt"])
    args = evaluator.parse_args()
    assert args.perturbation is None and args.seed == 42


def test_refuses_to_overwrite_an_earlier_run(evaluator, monkeypatch, tmp_path):
    (tmp_path / "deit_tiny").mkdir()
    (tmp_path / "deit_tiny" / "final_evaluation.json").write_text("{}")
    monkeypatch.setattr(
        "sys.argv",
        [
            "evaluate_detector",
            "--model",
            "deit_tiny",
            "--checkpoint",
            "missing.pt",
            "--perturbation",
            "blur:1.0",
            "--results-dir",
            str(tmp_path),
        ],
    )
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        evaluator.main(evaluator.parse_args())
    assert (tmp_path / "deit_tiny" / "final_evaluation.json").read_text() == "{}"
