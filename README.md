# Clinical Data Listings in Python

I'm a clinical SAS programmer. Most of my day job is listings, reconciliation programs
and Excel outputs built with DATA steps, PROC SQL and PROC REPORT. I wanted to see how
much of that I could do in Python, so I took the standard ICH E3 16.2 subject listings
and built them end to end with pandas.

Everything here runs on simulated data. No real subjects, sponsors or studies.

## What it does

- Creates SDTM-like data for a fake study (CLP-101: 60 subjects, 3 sites, Placebo / Drug X 10 mg / Drug X 20 mg)
- Builds 9 listings from that data
- Writes one Excel workbook (index sheet + a sheet per listing) and one PDF per listing
- Runs QC checks with pytest

Listings:

| No. | Listing | Domains |
|---|---|---|
| 16.2.1 | Subject Disposition | DM, DS |
| 16.2.4 | Demographics and Baseline Characteristics | DM, VS |
| 16.2.5 | Study Drug Exposure | DM, EX |
| 16.2.7.1 | Adverse Events | DM, AE |
| 16.2.7.2 | Serious Adverse Events | DM, AE |
| 16.2.7.3 | AEs Leading to Study Drug Discontinuation | DM, AE |
| 16.2.8.1 | Lab Values Outside Normal Range | DM, LB |
| 16.2.8.2 | Vital Signs | DM, VS |
| 16.2.9 | Prior and Concomitant Medications | DM, CM |

I kept the usual output conventions:
- sorted by arm, subject, then date or visit
- dates shown with study day, for example `2025-05-20 (29)`, no day 0
- PDF in landscape with page x of y, header repeating on every page, footnotes, program name and run date
- arm and subject printed once per group, like GROUP/ORDER columns in PROC REPORT

## About the simulated data

I didn't want completely random data, so a few things are built in:
- around 15% of subjects discontinue early, and their visits stop there
- if DS says a subject discontinued due to an AE, there's an AE with action "Drug withdrawn"
- AE rate goes up with dose, with a few SAEs
- a small ALT/AST increase on the 20 mg arm after baseline
- some con meds are prior, some concomitant, some ongoing

A fixed seed means every run gives the same data, so outputs can be compared run to run.

## SAS vs Python, how I mapped it

| What I'd do in SAS | What I used here |
|---|---|
| DATA step merge / PROC SQL join | `pandas.merge` |
| PROC SORT | `sort_values` with a categorical for arm order |
| PROC TRANSPOSE | `pivot_table` (vitals) |
| PROC REPORT + ODS EXCEL | `openpyxl` |
| PROC REPORT + ODS PDF | `reportlab` |
| `0.All run.sas` driver | `run_all.py` |
| Independent double programming | `pytest` checks |

## Folder structure

```
clinical-listings-python/
├── clinlist/
│   ├── simulate.py     # creates the fake SDTM data
│   ├── listings.py     # one function per listing
│   └── writers.py      # Excel + PDF output
├── data/               # simulated domains (CSV)
├── output/             # Excel workbook + pdf/ folder
├── tests/
│   └── test_listings.py
└── run_all.py          # runs everything
```

## How to run

```bash
pip install -r requirements.txt
python run_all.py               # uses data/ if already there
python run_all.py --resimulate  # creates fresh data first
pytest -q
```

No Python on your machine? It also runs in Google Colab. Upload the zip, unzip it,
`pip install reportlab`, then run the same commands with `!` in front.

## QC

`tests/test_listings.py` re-derives each listing's record count straight from the source
domains and compares it with the listing output. It also checks:
- same seed gives same data
- sort order (arm, then subject)
- AE discontinuations in DS match AEs with action "Drug withdrawn"
- no AE starts before first dose

To check the tests actually catch problems, change the SAE filter in `l_sae` to
`AESER == "N"` and run pytest again. It should fail.

## Adding a new listing

1. Add a function in `clinlist/listings.py` that returns a `Listing` (number, title, population, data, footnotes)
2. Add it to `ALL_LISTINGS`
3. Run `python run_all.py`, the Excel sheet and PDF get created automatically

## Things I'd like to add next

- ADaM-style datasets (ADSL, ADAE) in between instead of listing straight from SDTM
- RTF output, since most submissions still want RTF
- A couple of summary tables (AE by SOC/PT, demographics summary)

## Note

I used an AI assistant while building this, mainly for the Python syntax and the
reportlab/openpyxl formatting parts. The listing design, derivations, conventions and QC
approach come from how I do this work in SAS.
