"""Research reference calculations only. Caller verifies context, units and collection time."""
from decimal import Decimal
from math import isfinite


def number(x, *, zero=False):
    if type(x) not in (int, float) or not isfinite(x) or x < 0 or (not zero and x == 0):
        raise ValueError("Expected confirmed numeric input in the specified unit")
    return x


def require(condition):
    if not condition:
        raise ValueError("Outside supported scope or unresolved input")


def egfr(age, sex, cr_umol_l, *, renal_ok):
    """CKD-EPI 2021 creatinine. renal_ok includes all K01 context checks."""
    require(type(age) is int and age >= 18 and sex in ("F", "M") and renal_ok is True)
    k, alpha, factor = (0.7, -0.241, 1.012) if sex == "F" else (0.9, -0.302, 1)
    x = number(cr_umol_l) / 88.4 / k
    result = 142 * min(x, 1)**alpha * max(x, 1)**-1.2 * 0.9938**age * factor
    return result, ("review_young_adult" if age <= 25 else "adult")


def fib4(age, ast_u_l, alt_u_l, plt_109_l, *, fatty_liver_path, acute):
    require(type(age) is int and 35 <= age <= 65 and fatty_liver_path is True and acute is False)
    ast, alt, plt = [Decimal(str(number(v))) for v in (ast_u_l, alt_u_l, plt_109_l)]
    value = age * ast / (plt * alt.sqrt())
    flag = "low" if value < Decimal("1.30") else "review_high" if value > Decimal("2.67") else "secondary"
    return float(value), flag


def hb_grade(age, sex, hb_g_l, *, pregnant, smoking, altitude_m, adjusted):
    require(type(age) is int and 15 <= age <= 65 and sex in ("F", "M"))
    require(pregnant is False or (sex == "M" and pregnant == "na"))
    require(smoking is False and adjusted is False and number(altitude_m, zero=True) < 500)
    hb = number(hb_g_l)
    if hb < 80:
        return "severe"
    if hb < 110:
        return "moderate"
    return "mild" if hb < (120 if sex == "F" else 130) else "not_below_cutoff"


def gfr_category(value):
    """NKF GFR category, never a diagnosis of chronicity."""
    number(value)
    for lower, code, meaning in (
        (90, "G1", "正常或偏高"),
        (60, "G2", "轻度降低"),
        (45, "G3a", "轻至中度降低"),
        (30, "G3b", "中至重度降低"),
        (15, "G4", "重度降低"),
        (0, "G5", "处于肾衰竭数值范围"),
    ):
        if value >= lower:
            return code, meaning
