"""
--------------------------------------------------------------------------------
Program    : listings.py
Project    : clinical-listings-python (study CLP-101, simulated)
Author     : Nishanth
Purpose    : Listing logic, one function per listing (ICH E3 16.2 numbering).
Input      : SDTM domains (dict of DataFrames)
Output     : Listing objects passed to writers.py
Notes      : Sort is arm > subject > date/visit, same as the SAS versions.
--------------------------------------------------------------------------------
Modification history
  Date        By         Change
  11DEC2026   Nishanth   Initial version
--------------------------------------------------------------------------------
"""

from dataclasses import dataclass, field

import pandas as pd

ARM_ORDER = ["Placebo", "Drug X 10 mg", "Drug X 20 mg"]


@dataclass
class Listing:
    number: str
    title: str
    population: str
    df: pd.DataFrame
    footnotes: list = field(default_factory=list)
    group_cols: list = field(default_factory=lambda: ["Treatment", "Subject"])  # blanked when repeated in PDF
    widths: dict = field(default_factory=dict)  # relative column widths for PDF

    @property
    def sheet_name(self):
        return "L" + self.number.replace(".", "_")


def _arm_sort(df, *more):
    # arm order is not alphabetical so using a categorical, like an ARMN var in SAS
    df = df.copy()
    df["_arm"] = pd.Categorical(df["Treatment"], ARM_ORDER, ordered=True)
    df = df.sort_values(["_arm", "Subject", *more]).drop(columns="_arm")
    return df.reset_index(drop=True)


def _dm_keys(dm):
    return dm[["USUBJID", "SUBJID", "ARM", "RFSTDTC"]].rename(
        columns={"SUBJID": "Subject", "ARM": "Treatment"})


def _study_day(dtc, rfstdtc):
    # study day, no day 0 (same as ADY derivation in SAS)
    d = (pd.to_datetime(dtc) - pd.to_datetime(rfstdtc)).dt.days
    return d.where(d < 0, d + 1).astype("Int64")


def _date_dy(dtc, dy):
    # display as 2025-04-01 (15)
    out = dtc.fillna("").astype(str)
    has = out != ""
    out[has] = out[has] + " (" + dy[has].astype(str) + ")"
    return out


# --------------------------------------------------------------------------- 16.2.1
def l_disposition(d):
    dm, ds = d["DM"], d["DS"]
    ic = ds[ds["DSCAT"] == "PROTOCOL MILESTONE"][["USUBJID", "DSSTDTC"]].rename(columns={"DSSTDTC": "IC"})
    disp = ds[ds["DSCAT"] == "DISPOSITION EVENT"][["USUBJID", "DSDECOD", "DSSTDTC"]]
    df = (_dm_keys(dm).merge(dm[["USUBJID", "SITEID", "RFENDTC"]], on="USUBJID")
          .merge(ic, on="USUBJID", how="left").merge(disp, on="USUBJID", how="left"))
    df["Status"] = df["DSDECOD"].map(lambda x: "Completed" if x == "COMPLETED" else "Discontinued")
    df["Reason"] = df["DSDECOD"].where(df["DSDECOD"] != "COMPLETED", "").str.capitalize()
    df["Day"] = _study_day(df["DSSTDTC"], df["RFSTDTC"])
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"], "Site": df["SITEID"],
        "Informed Consent Date": df["IC"], "First Dose Date": df["RFSTDTC"],
        "Last Dose Date": df["RFENDTC"], "Completion Status": df["Status"],
        "Reason for Discontinuation": df["Reason"],
        "Date of Completion / Discontinuation (Day)": _date_dy(df["DSSTDTC"], df["Day"]),
    })
    return Listing("16.2.1", "Subject Disposition", "All Randomized Subjects", _arm_sort(out),
                   ["Day = study day relative to first dose date (Day 1)."],
                   widths={"Reason for Discontinuation": 1.6,
                           "Date of Completion / Discontinuation (Day)": 1.6})


# --------------------------------------------------------------------------- 16.2.4
def l_demographics(d):
    dm, vs = d["DM"], d["VS"]
    wt = vs[(vs["VSTESTCD"] == "WEIGHT") & (vs["VISIT"] == "BASELINE")][["USUBJID", "VSORRES"]]
    df = _dm_keys(dm).merge(dm[["USUBJID", "AGE", "SEX", "RACE", "ETHNIC", "BRTHDTC"]], on="USUBJID") \
        .merge(wt, on="USUBJID", how="left")
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"], "Birth Year": df["BRTHDTC"],
        "Age (years)": df["AGE"], "Sex": df["SEX"].map({"M": "Male", "F": "Female"}),
        "Race": df["RACE"].str.title(), "Ethnicity": df["ETHNIC"].str.title(),
        "Baseline Weight (kg)": df["VSORRES"],
    })
    return Listing("16.2.4", "Demographics and Baseline Characteristics", "Safety Population",
                   _arm_sort(out), ["Age is calculated at the date of first dose."],
                   widths={"Race": 1.8, "Ethnicity": 1.8})


# --------------------------------------------------------------------------- 16.2.5
def l_exposure(d):
    df = _dm_keys(d["DM"]).merge(d["EX"], on="USUBJID")
    dur = (pd.to_datetime(df["EXENDTC"]) - pd.to_datetime(df["EXSTDTC"])).dt.days + 1
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"],
        "Dose": df["EXDOSE"].astype(str) + " " + df["EXDOSU"],
        "Form / Route / Frequency": df["EXDOSFRM"].str.title() + " / " + df["EXROUTE"].str.title() + " / " + df["EXDOSFRQ"],
        "Start Date": df["EXSTDTC"], "End Date": df["EXENDTC"], "Duration (days)": dur,
    })
    return Listing("16.2.5", "Study Drug Exposure", "Safety Population", _arm_sort(out),
                   ["Duration (days) = end date - start date + 1."],
                   widths={"Form / Route / Frequency": 1.6})


# --------------------------------------------------------------------------- 16.2.7.x
def _ae_frame(d, mask=None):
    ae = d["AE"] if mask is None else d["AE"][mask(d["AE"])]
    df = _dm_keys(d["DM"]).merge(ae, on="USUBJID")
    en_dy = _study_day(df["AEENDTC"].replace("", pd.NA), df["RFSTDTC"])
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"],
        "System Organ Class / Preferred Term / Verbatim Term":
            df["AEBODSYS"] + " /\n" + df["AEDECOD"] + " /\n" + df["AETERM"],
        "Start Date (Day)": _date_dy(df["AESTDTC"], df["AESTDY"].astype("Int64")),
        "End Date (Day)": _date_dy(df["AEENDTC"].replace("", pd.NA), en_dy).replace("", "Ongoing"),
        "Severity": df["AESEV"].str.title(), "Serious": df["AESER"].map({"Y": "Yes", "N": "No"}),
        "Relationship": df["AEREL"].str.title(), "Action Taken": df["AEACN"].str.title(),
        "Outcome": df["AEOUT"].str.title(),
        "_st": df["AESTDTC"],
    })
    return _arm_sort(out, "_st").drop(columns="_st")


AE_WIDTHS = {"System Organ Class / Preferred Term / Verbatim Term": 3.2, "Outcome": 1.6,
             "Start Date (Day)": 1.3, "End Date (Day)": 1.3}
AE_FOOT = ["Adverse events coded with MedDRA (simulated coding).",
           "Day = study day relative to first dose date (Day 1)."]


def l_ae(d):
    return Listing("16.2.7.1", "Adverse Events", "Safety Population", _ae_frame(d), AE_FOOT, widths=AE_WIDTHS)


def l_sae(d):
    return Listing("16.2.7.2", "Serious Adverse Events", "Safety Population",
                   _ae_frame(d, lambda a: a["AESER"] == "Y"), AE_FOOT, widths=AE_WIDTHS)


def l_ae_disc(d):
    return Listing("16.2.7.3", "Adverse Events Leading to Study Drug Discontinuation", "Safety Population",
                   _ae_frame(d, lambda a: a["AEACN"] == "DRUG WITHDRAWN"), AE_FOOT, widths=AE_WIDTHS)


# --------------------------------------------------------------------------- 16.2.8.x
def l_lab_abnormal(d):
    lb = d["LB"][d["LB"]["LBNRIND"] != "NORMAL"]
    df = _dm_keys(d["DM"]).merge(lb, on="USUBJID")
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"],
        "Category": df["LBCAT"].str.title(), "Test (Unit)": df["LBTEST"] + " (" + df["LBORRESU"] + ")",
        "Visit": df["VISIT"].str.title(), "Date (Day)": _date_dy(df["LBDTC"], df["LBDY"]),
        "Result": df["LBORRES"].map("{:g}".format),
        "Normal Range": df["LBORNRLO"].map("{:g}".format) + " - " + df["LBORNRHI"].map("{:g}".format),
        "Flag": df["LBNRIND"].map({"HIGH": "H", "LOW": "L"}),
        "_v": df["VISITNUM"],
    })
    return Listing("16.2.8.1", "Laboratory Values Outside the Normal Range", "Safety Population",
                   _arm_sort(out, "Category", "Test (Unit)", "_v").drop(columns="_v"),
                   ["H = above upper limit of normal, L = below lower limit of normal.",
                    "Only results outside the normal range are listed."],
                   widths={"Test (Unit)": 2.2, "Date (Day)": 1.3})


def l_vitals(d):
    vs = d["VS"]
    # PROC TRANSPOSE equivalent, one row per subject/visit
    wide = vs.pivot_table(index=["USUBJID", "VISITNUM", "VISIT", "VSDTC", "VSDY"],
                          columns="VSTESTCD", values="VSORRES", aggfunc="first").reset_index()
    df = _dm_keys(d["DM"]).merge(wide, on="USUBJID")
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"], "Visit": df["VISIT"].str.title(),
        "Date (Day)": _date_dy(df["VSDTC"], df["VSDY"].astype("Int64")),
        "Systolic BP (mmHg)": df["SYSBP"], "Diastolic BP (mmHg)": df["DIABP"],
        "Pulse (beats/min)": df["PULSE"], "Temperature (C)": df["TEMP"], "Weight (kg)": df["WEIGHT"],
        "_v": df["VISITNUM"],
    })
    return Listing("16.2.8.2", "Vital Signs", "Safety Population", _arm_sort(out, "_v").drop(columns="_v"),
                   ["Day = study day relative to first dose date (Day 1)."], widths={"Date (Day)": 1.3})


# --------------------------------------------------------------------------- 16.2.9
def l_conmeds(d):
    df = _dm_keys(d["DM"]).merge(d["CM"], on="USUBJID")
    prior = pd.to_datetime(df["CMSTDTC"]) < pd.to_datetime(df["RFSTDTC"])
    out = pd.DataFrame({
        "Treatment": df["Treatment"], "Subject": df["Subject"],
        "Medication / Standardized Name": df["CMTRT"] + " /\n" + df["CMDECOD"],
        "Indication": df["CMINDC"],
        "Dose / Unit / Frequency / Route": df["CMDOSE"].astype(str) + " " + df["CMDOSU"] + " / "
                                           + df["CMDOSFRQ"] + " / " + df["CMROUTE"].str.title(),
        "Start Date": df["CMSTDTC"], "End Date": df["CMENDTC"].fillna("").replace("", "Ongoing"),
        "Prior / Concomitant": prior.map({True: "Prior", False: "Concomitant"}),
        "_st": df["CMSTDTC"],
    })
    return Listing("16.2.9", "Prior and Concomitant Medications", "Safety Population",
                   _arm_sort(out, "_st").drop(columns="_st"),
                   ["Prior = started before first dose of study drug.",
                    "Medications coded with WHO Drug (simulated coding)."],
                   widths={"Medication / Standardized Name": 1.8, "Dose / Unit / Frequency / Route": 2.0,
                           "Indication": 1.4})


ALL_LISTINGS = [l_disposition, l_demographics, l_exposure, l_ae, l_sae, l_ae_disc,
                l_lab_abnormal, l_vitals, l_conmeds]


def build_all(domains):
    return [f(domains) for f in ALL_LISTINGS]
