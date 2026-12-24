"""Run the existing descriptive and R workflows in a new, minimal disposable copy.

Only code and the two published derived inputs are copied. No human review sheet,
archived model, raw export, or private file is copied or overwritten.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from workflow_safety import ROOT, prepare_output_directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if shutil.which("Rscript") is None:
        parser.error("Rscript is required, with MASS and jsonlite installed")
    run = prepare_output_directory(args.output)
    (run / "code").mkdir()
    for source in (ROOT / "code").iterdir():
        if source.suffix in {".py", ".R"}:
            shutil.copy2(source, run / "code" / source.name)
    for name in ["data/processed/primary_analysis_provisional.csv.gz",
                 "data/harmonization/recomputation_feasibility_products.csv.gz"]:
        target = run / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    commands = [[sys.executable, "-B", "code/descriptive_stage.py"],
                ["Rscript", "code/early_inference.R"],
                ["Rscript", "code/partial_po.R"],
                ["Rscript", "code/plot_partial_po.R"]]
    for i, command in enumerate(commands, 1):
        print("Running:", " ".join(command), flush=True)
        with (run / f"step-{i}.log").open("w") as log:
            subprocess.run(command, cwd=run, stdout=log, stderr=subprocess.STDOUT, check=True)
    print("Legacy outputs and execution logs:", run)


if __name__ == "__main__":
    main()
