"""
--------------------------------------------------------------------------------
Program    : test_listings.py
Project    : clinical-listings-python (study CLP-101, simulated)
Author     : Nishanth
Purpose    : QC checks. Record counts derived again from source and compared to each listing.
Input      : simulated domains
Output     : pytest pass/fail
Notes      : My way of doing independent double programming in Python.
--------------------------------------------------------------------------------
Modification history
  Date        By         Change
  11DEC2026   Nishanth   Initial version
--------------------------------------------------------------------------------
"""

import pandas as pd
import pytest

from clinlist.listings import build_all
from clinlist.simulate import simulate


@pytest.fixture(scope="module")
def domains():
    return simulate()


@pytest.fixture(scope="module")
def listings(domains):
    return {l.number: l for l in build_all(domains)}


def test_simulation_is_reproducible():
    a, b = simulate(), simulate()
    for k in a:
        pd.testing.assert_frame_equal(a[k], b[k])


def test_one_row_per_subject(domains, listings):
    n = domains["DM"]["USUBJID"].nunique()
    for num in ("16.2.1", "16.2.4", "16.2.5"):
        assert len(listings[num].df) == n, num


def test_ae_counts(domains, listings):
    ae = domains["AE"]
    assert len(listings["16.2.7.1"].df) == len(ae)
    assert len(listings["16.2.7.2"].df) == (ae["AESER"] == "Y").sum()
    assert len(listings["16.2.7.3"].df) == (ae["AEACN"] == "DRUG WITHDRAWN").sum()


def test_ae_discontinuations_match_disposition(domains):
    ds, ae = domains["DS"], domains["AE"]
    disc = set(ds.loc[ds["DSDECOD"] == "ADVERSE EVENT", "USUBJID"])
    withdrawn = set(ae.loc[ae["AEACN"] == "DRUG WITHDRAWN", "USUBJID"])
    assert disc == withdrawn


def test_lab_abnormal_flags(domains, listings):
    lb = domains["LB"]
    out_of_range = ((lb["LBORRES"] < lb["LBORNRLO"]) | (lb["LBORRES"] > lb["LBORNRHI"])).sum()
    assert len(listings["16.2.8.1"].df) == out_of_range


def test_vitals_one_row_per_visit(domains, listings):
    vs = domains["VS"]
    assert len(listings["16.2.8.2"].df) == vs[["USUBJID", "VISITNUM"]].drop_duplicates().shape[0]


def test_conmeds_count(domains, listings):
    assert len(listings["16.2.9"].df) == len(domains["CM"])


def test_sorted_by_arm_then_subject(listings):
    order = {"Placebo": 0, "Drug X 10 mg": 1, "Drug X 20 mg": 2}
    for lst in listings.values():
        keys = list(zip(lst.df["Treatment"].map(order), lst.df["Subject"]))
        assert keys == sorted(keys), lst.number


def test_ae_dates_not_before_first_dose(domains):
    ae = domains["AE"].merge(domains["DM"][["USUBJID", "RFSTDTC"]], on="USUBJID")
    assert (pd.to_datetime(ae["AESTDTC"]) >= pd.to_datetime(ae["RFSTDTC"])).all()
