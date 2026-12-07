# Data

The final training code uses the two finalized **ClearML Dataset** versions created for this project.

- Tiny-GenImage v1.0: `fa50f8f521e84d869134e01276c31843`
- X-AIGD-Labeled v1.0: `e89e43f6109e4020aac0952af699531b`

The training scripts call `Dataset.get(dataset_id=...)` and use `get_local_copy()` so AWS training uses the exact immutable dataset versions that were inspected before training.

The ClearML datasets contain original parquet shards only. `datasets.load_dataset("parquet", ...)` creates its own local Arrow cache when training starts, so allow sufficient disk space on AWS.

Do not commit downloaded datasets, ClearML cache directories, or credentials to Git.
