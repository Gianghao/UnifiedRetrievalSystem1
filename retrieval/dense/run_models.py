"""Run every model in config.MODELS on one dataset, then score them side by side.

python run_models.py [dataset] [k] [model ...]
  python run_models.py                       -> all 4 models on chat_10000, k=10
  python run_models.py toy 5                 -> all 4 on the toy set
  python run_models.py chat_10000 10 bge-m3 e5-small

Each model runs in its OWN process: peak-VRAM numbers are per process, so sharing one
process would mix one model's memory into the next one's number.
"""

import os
import subprocess
import sys
from pathlib import Path

from config import MODELS

DENSE = Path(__file__).resolve().parent


def main(dataset="chat_10000", k="10", *models):
    models = models or list(MODELS)
    env = {**os.environ, "HF_HUB_OFFLINE": os.environ.get("HF_HUB_OFFLINE", "1")}  # cached models only
    python = [sys.executable, "-X", "utf8"]  # -X utf8: Vietnamese text prints on Windows

    for m in models:
        print(f"\n=== {m} ===", flush=True)
        subprocess.run([*python, "search_numpy.py", m, dataset, k], cwd=DENSE, env=env, check=True)

    runs = [f"runs/{dataset}_{m}_top{k}.jsonl" for m in models]
    subprocess.run([*python, "evaluate.py", dataset, k, *runs], cwd=DENSE, env=env, check=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
