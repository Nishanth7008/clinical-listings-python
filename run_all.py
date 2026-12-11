"""
--------------------------------------------------------------------------------
Program    : run_all.py
Project    : clinical-listings-python (study CLP-101, simulated)
Author     : Nishanth
Purpose    : Driver program, runs everything end to end (like 0.All run.sas).
Input      : data/*.csv (simulated if not present)
Output     : output/
Notes      : python run_all.py  |  python run_all.py --resimulate
--------------------------------------------------------------------------------
Modification history
  Date        By         Change
  11DEC2026   Nishanth   Initial version
--------------------------------------------------------------------------------
"""

import argparse
from pathlib import Path

import pandas as pd

from clinlist.listings import build_all
from clinlist.simulate import simulate, write_csv
from clinlist.writers import write_all

ROOT = Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "output"
DOMAINS = ["DM", "DS", "EX", "AE", "CM", "VS", "LB"]


def read_domains(folder):
    return {d: pd.read_csv(folder / f"{d.lower()}.csv", dtype={"SUBJID": str, "SITEID": str})
            for d in DOMAINS}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resimulate", action="store_true", help="regenerate the simulated data first")
    args = ap.parse_args()

    if args.resimulate or not (DATA / "dm.csv").exists():
        write_csv(simulate(), DATA)
        print(f"Simulated data written to {DATA}")

    domains = read_domains(DATA)
    listings = build_all(domains)
    write_all(listings, OUT)

    print(f"\n{'Listing':10s} {'Records':>8s}  Title")
    for lst in listings:
        print(f"{lst.number:10s} {len(lst.df):8d}  {lst.title}")
    print(f"\nOutputs in {OUT}")


if __name__ == "__main__":
    main()
