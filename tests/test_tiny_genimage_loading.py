"""Validation-only loading of Tiny-GenImage parquet shards from a local directory.

Needs the research dependencies (datasets, pyarrow, scikit-learn); skipped where they
aren't installed, such as the deployment-image CI job.
"""

from io import BytesIO

import pytest

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
pytest.importorskip("datasets")
pytest.importorskip("sklearn")

from PIL import Image  # noqa: E402

from src.datasets.tiny_genimage import (  # noqa: E402
    load_official_validation_dataset,
    load_tiny_genimage,
)


def _png(colour):
    buf = BytesIO()
    Image.new("RGB", (8, 8), colour).save(buf, format="PNG")
    return buf.getvalue()


def _write_shard(path, rows):
    table = pa.table(
        {
            "image": [{"bytes": _png(c), "path": None} for c, _, _ in rows],
            "label": [label for _, label, _ in rows],
            "generator": [gen for _, _, gen in rows],
        }
    )
    pq.write_table(table, path)


@pytest.fixture
def validation_only_dir(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    _write_shard(data / "validation-00000-of-00002.parquet", [((255, 0, 0), 0, 0), ((0, 255, 0), 1, 4)])
    _write_shard(data / "validation-00001-of-00002.parquet", [((0, 0, 255), 1, 8)])
    return tmp_path


def test_validation_loader_needs_no_train_shards(validation_only_dir, tmp_path):
    ds, raw, root = load_official_validation_dataset(
        local_dir=validation_only_dir, cache_dir=tmp_path / "cache"
    )
    assert root == validation_only_dir.resolve()
    assert len(ds) == 3
    # Shard order and row order are preserved; labels and generator IDs pass through unchanged.
    assert list(raw["label"]) == [0, 1, 1]
    assert list(raw["generator"]) == [0, 4, 8]
    sample = ds[1]
    assert tuple(sample["image"].shape) == (3, 224, 224)
    assert int(sample["label"]) == 1 and int(sample["generator"]) == 4


def test_full_loader_still_requires_train_shards(validation_only_dir, tmp_path):
    with pytest.raises(FileNotFoundError, match="train-"):
        load_tiny_genimage(local_dir=validation_only_dir, cache_dir=tmp_path / "cache")
