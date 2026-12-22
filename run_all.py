"""Rebuild the saved experiments and report figures without opening any editors."""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with (ROOT / "data/pairs.csv").open(newline="") as file:
        pairs = list(csv.DictReader(file))
    if not pairs:
        parser.error("data/pairs.csv tidak memuat pasangan.")

    foregrounds = dict.fromkeys(Path(pair["foreground"]).stem for pair in pairs)
    required = [
        *(ROOT / "data" / pair[role] for pair in pairs
          for role in ("foreground", "background", "reference") if pair[role].strip()),
        *(ROOT / "data/trimaps" / f"{name}.png" for name in foregrounds),
        *(ROOT / "data/placements" / f"pair_{p['id']}.json" for p in pairs),
        ROOT / "data/alpha_reference/boneka_alpha_acuan.png",
        ROOT / "data/alpha_reference/vas_alpha_acuan.png",
        ROOT / "data/penilaian_responden.csv",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    if missing:
        parser.error("File masukan belum tersedia:\n  " + "\n  ".join(missing))

    # Store caches outside version control and reuse the locally downloaded weights.
    env = os.environ.copy()
    env["PYTHONHASHSEED"] = "0"
    env.setdefault("TORCH_HOME", str(ROOT / ".venv/torch-cache"))
    env.setdefault("MPLCONFIGDIR", str(ROOT / ".venv/mpl-cache"))
    env.setdefault("NUMBA_CACHE_DIR", str(ROOT / ".venv/numba-cache"))

    def run(script, *args):
        print("\n> " + " ".join([script, *args]), flush=True)
        subprocess.run([sys.executable, str(ROOT / script), *args], cwd=ROOT, env=env, check=True)

    try:
        run("prepare_data.py")
        for name in foregrounds:
            run("run_matting.py", "--image", name)
        for pair in pairs:
            run("run_blending.py", "--pair", pair["id"], "--render")
            if pair["reference"].strip():
                run("evaluate_composites.py", "--pair", pair["id"])
                run("run_ablation.py", "--pair", pair["id"])
        run("evaluate_mattes.py", "--measure")
        run("build_report_assets.py")
    except subprocess.CalledProcessError as error:
        parser.exit(error.returncode or 1, f"\nPipeline berhenti pada {Path(error.cmd[1]).name}.\n")
    print("\nSelesai. Tabel dan gambar tersedia di results/.")


if __name__ == "__main__":
    main()
