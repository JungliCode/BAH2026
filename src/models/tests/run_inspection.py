import logging
from pathlib import Path
from src.models.inspector import inspect_checkpoint

logging.basicConfig(level=logging.INFO)

p1 = Path("d:/ISRO/BAH2026/checkpoints/segformer_deepglobe_phase1")
p2 = Path("d:/ISRO/BAH2026/checkpoints/segformer_sentinel_phase2")

print("--- Phase 1 ---")
r1 = inspect_checkpoint(p1)
for k, v in r1.items():
    if k == "top_level_keys":
        print(f"{k}: {v[:10]}")
    else:
        print(f"{k}: {v}")

print("\n--- Phase 2 ---")
r2 = inspect_checkpoint(p2)
for k, v in r2.items():
    if k == "top_level_keys":
        print(f"{k}: {v[:10]}")
    else:
        print(f"{k}: {v}")
