"""
--------------------------------------------------------------------------------
Program    : simulate.py
Project    : clinical-listings-python (study CLP-101, simulated)
Author     : Nishanth
Purpose    : Create SDTM-like test data (DM DS EX AE CM VS LB) for a made up 3 arm study.
Input      : none
Output     : data/*.csv
Notes      : All data is fake. Fixed seed so every run gives same data.
--------------------------------------------------------------------------------
Modification history
  Date        By         Change
  11DEC2026   Nishanth   Initial version
--------------------------------------------------------------------------------
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd

STUDYID = "CLP-101"
SEED = 2026
N_SUBJECTS = 60

SITES = ["101", "102", "103"]
ARMS = {
    "PBO": "Placebo",
    "D10": "Drug X 10 mg",
    "D20": "Drug X 20 mg",
}

VISITS = [  # (VISITNUM, VISIT, study day)
    (1, "SCREENING", -14),
    (2, "BASELINE", 1),
    (3, "WEEK 2", 15),
    (4, "WEEK 4", 29),
    (5, "WEEK 8", 57),
    (6, "WEEK 12", 85),
]

AE_TERMS = [  # (AETERM, AEDECOD, AEBODSYS)
    ("Headache", "Headache", "Nervous system disorders"),
    ("Dizziness", "Dizziness", "Nervous system disorders"),
    ("Nausea", "Nausea", "Gastrointestinal disorders"),
    ("Diarrhoea", "Diarrhoea", "Gastrointestinal disorders"),
    ("Vomiting", "Vomiting", "Gastrointestinal disorders"),
    ("Fatigue", "Fatigue", "General disorders and administration site conditions"),
    ("Injection site pain", "Injection site pain", "General disorders and administration site conditions"),
    ("Common cold", "Nasopharyngitis", "Infections and infestations"),
    ("Urinary tract infection", "Urinary tract infection", "Infections and infestations"),
    ("Back pain", "Back pain", "Musculoskeletal and connective tissue disorders"),
    ("Rash", "Rash", "Skin and subcutaneous tissue disorders"),
    ("Raised ALT", "Alanine aminotransferase increased", "Investigations"),
    ("Insomnia", "Insomnia", "Psychiatric disorders"),
]
SAE_TERMS = [
    ("Pneumonia", "Pneumonia", "Infections and infestations"),
    ("Atrial fibrillation", "Atrial fibrillation", "Cardiac disorders"),
    ("Acute kidney injury", "Acute kidney injury", "Renal and urinary disorders"),
]

CM_DRUGS = [  # (CMTRT, CMDECOD, CMINDC, dose, unit, route, freq)
    ("Paracetamol", "PARACETAMOL", "Headache", 500, "mg", "ORAL", "PRN"),
    ("Ibuprofen", "IBUPROFEN", "Back pain", 400, "mg", "ORAL", "TID"),
    ("Metformin", "METFORMIN", "Type 2 diabetes", 500, "mg", "ORAL", "BID"),
    ("Amlodipine", "AMLODIPINE", "Hypertension", 5, "mg", "ORAL", "QD"),
    ("Atorvastatin", "ATORVASTATIN", "Hyperlipidaemia", 20, "mg", "ORAL", "QD"),
    ("Omeprazole", "OMEPRAZOLE", "GERD", 20, "mg", "ORAL", "QD"),
    ("Ondansetron", "ONDANSETRON", "Nausea", 4, "mg", "ORAL", "PRN"),
    ("Cetirizine", "CETIRIZINE", "Rash", 10, "mg", "ORAL", "QD"),
]

VS_PARAMS = [  # (VSTESTCD, VSTEST, unit, mean, sd)
    ("SYSBP", "Systolic Blood Pressure", "mmHg", 126, 12),
    ("DIABP", "Diastolic Blood Pressure", "mmHg", 80, 8),
    ("PULSE", "Pulse Rate", "beats/min", 72, 9),
    ("TEMP", "Temperature", "C", 36.7, 0.3),
    ("WEIGHT", "Weight", "kg", 74, 12),
]

LB_PARAMS = [  # (LBTESTCD, LBTEST, LBCAT, unit, mean, sd, low, high)
    ("ALT", "Alanine Aminotransferase", "CHEMISTRY", "U/L", 24, 9, 7, 40),
    ("AST", "Aspartate Aminotransferase", "CHEMISTRY", "U/L", 22, 7, 8, 35),
    ("BILI", "Bilirubin", "CHEMISTRY", "umol/L", 10, 4, 3, 21),
    ("CREAT", "Creatinine", "CHEMISTRY", "umol/L", 80, 15, 53, 115),
    ("GLUC", "Glucose", "CHEMISTRY", "mmol/L", 5.4, 0.9, 3.9, 6.1),
    ("HGB", "Hemoglobin", "HEMATOLOGY", "g/L", 140, 13, 120, 170),
    ("WBC", "Leukocytes", "HEMATOLOGY", "10^9/L", 6.8, 1.7, 4.0, 11.0),
    ("PLAT", "Platelets", "HEMATOLOGY", "10^9/L", 250, 55, 150, 400),
]

DISCONTINUE_REASONS = ["ADVERSE EVENT", "WITHDRAWAL BY SUBJECT", "LOST TO FOLLOW-UP", "LACK OF EFFICACY"]


def _iso(d):
    return d.isoformat() if d is not None else ""


def simulate(seed=SEED, n=N_SUBJECTS):
    """Return a dict of SDTM-style DataFrames keyed by domain name."""
    rng = np.random.default_rng(seed)
    first_screen = date(2025, 3, 3)

    dm_rows, ds_rows, ex_rows = [], [], []
    subj_info = {}  # USUBJID -> (first dose date, last dose date, last visit index)

    arm_codes = np.tile(list(ARMS), int(np.ceil(n / len(ARMS))))[:n]
    rng.shuffle(arm_codes)

    for i in range(n):
        site = SITES[i % len(SITES)]
        subjid = f"{site}-{i // len(SITES) + 1:03d}"
        usubjid = f"{STUDYID}-{subjid}"
        armcd = arm_codes[i]

        screen_dt = first_screen + timedelta(days=int(rng.integers(0, 180)))
        rfst = screen_dt + timedelta(days=14)

        # completion vs early discontinuation (about 15% discontinue)
        if rng.random() < 0.15:
            last_visit_idx = int(rng.integers(2, len(VISITS) - 1))  # stops between week 2 and week 8
            reason = str(rng.choice(DISCONTINUE_REASONS))
        else:
            last_visit_idx = len(VISITS) - 1
            reason = "COMPLETED"
        rfen = rfst + timedelta(days=VISITS[last_visit_idx][2] - 1)

        sex = str(rng.choice(["M", "F"]))
        age = int(np.clip(rng.normal(52, 12), 18, 80))
        race = str(rng.choice(
            ["WHITE", "ASIAN", "BLACK OR AFRICAN AMERICAN", "OTHER"], p=[0.55, 0.25, 0.15, 0.05]))
        ethnic = str(rng.choice(["NOT HISPANIC OR LATINO", "HISPANIC OR LATINO"], p=[0.85, 0.15]))

        dm_rows.append(dict(
            STUDYID=STUDYID, DOMAIN="DM", USUBJID=usubjid, SUBJID=subjid, SITEID=site,
            RFSTDTC=_iso(rfst), RFENDTC=_iso(rfen), BRTHDTC=str(rfst.year - age),
            AGE=age, AGEU="YEARS", SEX=sex, RACE=race, ETHNIC=ethnic,
            ARMCD=armcd, ARM=ARMS[armcd], COUNTRY="IND",
        ))

        ds_rows.append(dict(
            STUDYID=STUDYID, DOMAIN="DS", USUBJID=usubjid, DSSEQ=1,
            DSTERM="INFORMED CONSENT OBTAINED", DSDECOD="INFORMED CONSENT OBTAINED",
            DSCAT="PROTOCOL MILESTONE", DSSTDTC=_iso(screen_dt),
        ))
        ds_rows.append(dict(
            STUDYID=STUDYID, DOMAIN="DS", USUBJID=usubjid, DSSEQ=2,
            DSTERM=reason, DSDECOD=reason, DSCAT="DISPOSITION EVENT", DSSTDTC=_iso(rfen),
        ))

        dose = {"PBO": 0, "D10": 10, "D20": 20}[armcd]
        ex_rows.append(dict(
            STUDYID=STUDYID, DOMAIN="EX", USUBJID=usubjid, EXSEQ=1,
            EXTRT=ARMS[armcd], EXDOSE=dose, EXDOSU="mg", EXDOSFRM="TABLET",
            EXDOSFRQ="QD", EXROUTE="ORAL", EXSTDTC=_iso(rfst), EXENDTC=_iso(rfen),
        ))
        subj_info[usubjid] = (rfst, rfen, last_visit_idx, armcd, sex)

    dm = pd.DataFrame(dm_rows)
    ds = pd.DataFrame(ds_rows)
    ex = pd.DataFrame(ex_rows)

    ae = _simulate_ae(rng, subj_info, ds)
    cm = _simulate_cm(rng, subj_info)
    vs = _simulate_vs(rng, subj_info)
    lb = _simulate_lb(rng, subj_info)

    return dict(DM=dm, DS=ds, EX=ex, AE=ae, CM=cm, VS=vs, LB=lb)


def _simulate_ae(rng, subj_info, ds):
    rows = []
    ae_discontinued = set(ds.loc[ds["DSDECOD"] == "ADVERSE EVENT", "USUBJID"])
    for usubjid, (rfst, rfen, _, armcd, _) in subj_info.items():
        rate = {"PBO": 1.2, "D10": 1.8, "D20": 2.4}[armcd]
        n_ae = int(rng.poisson(rate))
        if usubjid in ae_discontinued:
            n_ae = max(n_ae, 1)
        duration = (rfen - rfst).days
        events = []
        for _ in range(n_ae):
            serious = rng.random() < 0.06
            term, decod, bodsys = (SAE_TERMS if serious else AE_TERMS)[
                int(rng.integers(0, len(SAE_TERMS if serious else AE_TERMS)))]
            st = rfst + timedelta(days=int(rng.integers(0, max(duration, 1) + 1)))
            ongoing = rng.random() < 0.1
            en = None if ongoing else st + timedelta(days=int(rng.integers(1, 15)))
            sev = "SEVERE" if serious else str(rng.choice(["MILD", "MODERATE", "SEVERE"], p=[0.6, 0.32, 0.08]))
            rel = "NOT RELATED" if armcd == "PBO" and rng.random() < 0.7 else str(
                rng.choice(["NOT RELATED", "UNLIKELY RELATED", "POSSIBLY RELATED", "RELATED"]))
            events.append(dict(
                AETERM=term, AEDECOD=decod, AEBODSYS=bodsys, AESEV=sev,
                AESER="Y" if serious else "N", AEREL=rel,
                AEACN="DOSE NOT CHANGED", AEOUT="NOT RECOVERED/NOT RESOLVED" if ongoing else "RECOVERED/RESOLVED",
                AESTDTC=_iso(st), AEENDTC=_iso(en),
                AESTDY=(st - rfst).days + 1,
            ))
        if usubjid in ae_discontinued and events:
            events[0]["AEACN"] = "DRUG WITHDRAWN"
        for seq, e in enumerate(sorted(events, key=lambda x: x["AESTDTC"]), start=1):
            rows.append(dict(STUDYID=STUDYID, DOMAIN="AE", USUBJID=usubjid, AESEQ=seq, **e))
    return pd.DataFrame(rows)


def _simulate_cm(rng, subj_info):
    rows = []
    for usubjid, (rfst, rfen, _, _, _) in subj_info.items():
        picks = rng.choice(len(CM_DRUGS), size=int(rng.integers(0, 4)), replace=False)
        for seq, k in enumerate(sorted(picks), start=1):
            trt, decod, indc, dose, unit, route, freq = CM_DRUGS[k]
            prior = rng.random() < 0.5  # started before first dose
            st = rfst - timedelta(days=int(rng.integers(30, 900))) if prior else \
                rfst + timedelta(days=int(rng.integers(1, max((rfen - rfst).days, 2))))
            ongoing = rng.random() < 0.6
            en = None if ongoing else st + timedelta(days=int(rng.integers(5, 60)))
            rows.append(dict(
                STUDYID=STUDYID, DOMAIN="CM", USUBJID=usubjid, CMSEQ=seq,
                CMTRT=trt, CMDECOD=decod, CMINDC=indc, CMDOSE=dose, CMDOSU=unit,
                CMROUTE=route, CMDOSFRQ=freq, CMSTDTC=_iso(st), CMENDTC=_iso(en),
                CMENRF="ONGOING" if ongoing else "",
            ))
    return pd.DataFrame(rows)


def _simulate_vs(rng, subj_info):
    rows = []
    for usubjid, (rfst, _, last_idx, _, sex) in subj_info.items():
        base = {p[0]: rng.normal(p[3], p[4]) for p in VS_PARAMS}
        if sex == "F":
            base["WEIGHT"] -= 9
        seq = 0
        for vnum, visit, dy in VISITS[: last_idx + 1]:
            vdate = rfst + timedelta(days=dy - 1 if dy > 0 else dy)
            for testcd, test, unit, _, sd in VS_PARAMS:
                val = base[testcd] + rng.normal(0, sd * 0.25)
                seq += 1
                rows.append(dict(
                    STUDYID=STUDYID, DOMAIN="VS", USUBJID=usubjid, VSSEQ=seq,
                    VSTESTCD=testcd, VSTEST=test, VSORRES=round(val, 1), VSORRESU=unit,
                    VISITNUM=vnum, VISIT=visit, VSDTC=_iso(vdate), VSDY=dy,
                ))
    return pd.DataFrame(rows)


def _simulate_lb(rng, subj_info):
    rows = []
    for usubjid, (rfst, _, last_idx, armcd, _) in subj_info.items():
        base = {p[0]: rng.normal(p[4], p[5] * 0.6) for p in LB_PARAMS}
        seq = 0
        for vnum, visit, dy in VISITS[: last_idx + 1]:
            if visit not in ("SCREENING", "WEEK 4", "WEEK 12"):
                continue  # labs drawn at screening, week 4 and week 12 only
            vdate = rfst + timedelta(days=dy - 1 if dy > 0 else dy)
            for testcd, test, cat, unit, mean, sd, low, high in LB_PARAMS:
                val = base[testcd] + rng.normal(0, sd * 0.5)
                # a small liver signal on the high dose arm after baseline
                if testcd in ("ALT", "AST") and armcd == "D20" and dy > 1 and rng.random() < 0.25:
                    val *= rng.uniform(1.8, 3.5)
                val = max(val, 0.1)
                dec = 1 if mean < 20 else 0
                val = round(val, dec)
                nrind = "LOW" if val < low else "HIGH" if val > high else "NORMAL"
                seq += 1
                rows.append(dict(
                    STUDYID=STUDYID, DOMAIN="LB", USUBJID=usubjid, LBSEQ=seq,
                    LBTESTCD=testcd, LBTEST=test, LBCAT=cat,
                    LBORRES=val, LBORRESU=unit, LBORNRLO=low, LBORNRHI=high, LBNRIND=nrind,
                    VISITNUM=vnum, VISIT=visit, LBDTC=_iso(vdate), LBDY=dy,
                ))
    return pd.DataFrame(rows)


def write_csv(domains, folder):
    """Write each domain to <folder>/<domain>.csv (lowercase file names)."""
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, df in domains.items():
        df.to_csv(folder / f"{name.lower()}.csv", index=False)


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "data"
    doms = simulate()
    write_csv(doms, out)
    for k, v in doms.items():
        print(f"{k:3s} {len(v):5d} rows")
