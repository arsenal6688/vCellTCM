from __future__ import annotations

import argparse

from vcelltcm.config import load_config
from vcelltcm.pipeline_steps import step03_generate_virtual_population_scvi


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    cfg = load_config(args.config)
    step03_generate_virtual_population_scvi(cfg)


if __name__ == "__main__":
    main()

