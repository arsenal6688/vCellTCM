from __future__ import annotations

import argparse

from vcelltcm.config import load_config
from vcelltcm.pipeline_steps import step10_compute_rescue_score


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    cfg = load_config(args.config)
    step10_compute_rescue_score(cfg)


if __name__ == "__main__":
    main()

