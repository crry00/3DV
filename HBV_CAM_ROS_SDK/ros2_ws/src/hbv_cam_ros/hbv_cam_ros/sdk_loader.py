from __future__ import annotations

import os
import sys
from pathlib import Path


def find_repo_root(explicit_root: str = "") -> Path:
    candidates: list[Path] = []
    if explicit_root:
        candidates.append(Path(explicit_root).expanduser())
    env_root = os.environ.get("HBV_CAM_REPO_ROOT", "")
    if env_root:
        candidates.append(Path(env_root).expanduser())
    candidates.append(Path.cwd())
    candidates.extend(Path(__file__).resolve().parents)

    for candidate in candidates:
        candidate = candidate.resolve()
        if (candidate / "HBV_CAM" / "hbv_cam_sdk.py").exists():
            return candidate
    raise RuntimeError(
        "Could not locate HBV_CAM/hbv_cam_sdk.py. Run from the repository root "
        "or set HBV_CAM_REPO_ROOT."
    )


def load_hbv_sdk(explicit_root: str = ""):
    repo_root = find_repo_root(explicit_root)
    sdk_dir = repo_root / "HBV_CAM"
    if str(sdk_dir) not in sys.path:
        sys.path.insert(0, str(sdk_dir))
    import hbv_cam_sdk

    return hbv_cam_sdk, repo_root

