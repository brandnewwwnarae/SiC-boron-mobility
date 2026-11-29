"""피크 이동도 -> 게이트 20V 이동도 보정

논문에 나오는 이동도는 낮은 게이트 전압에서의 피크값이고, 실제 동작(20V)에서는 더 낮음.
논문 곡선에서 mu(20V) / mu(피크) 를 읽어 '유지율'을 구하고, 처리/미처리 유지율의 비를 비율에 곱함.

  f_t : 붕소 처리 소자 유지율 (4개 곡선)
  f_u : 미처리(대조군) 유지율. 대조군 곡선은 30V까지도 피크에 못 가서 20V/30V 로 대신하고,
        '피크 = 동작값' (f_u = 1) 가정도 같이 넣어서 범위를 넓힘.
  g = f_t / f_u  (4 x 2 = 8개 조합)
"""
import numpy as np

VGS_OP = 20.0


def _at(d, src, oxide, vgs, level=None):
    s = d[(d.source.str.startswith(src)) & (d.oxide == oxide) & (d.measure == "at_vgs")]
    if level is not None:
        s = s[s.b_level == level]
    return float(s[s.vgs_V == vgs].mu_cm2Vs.iloc[0])


def retention_factors(d):
    cab_peak = float(d[(d.source.str.startswith("Cabello2017")) & (d.oxide == "N2O-RTO+TEOS")
                       & (d.measure == "at_vgs")].mu_cm2Vs.max())
    oka_peak = float(d[d.row_id == "X03"].mu_cm2Vs.iloc[0])            # 논문 본문에 적힌 피크 102
    soler_hi_peak = float(d[d.row_id == "S17hp"].mu_cm2Vs.iloc[0])
    soler_lo_peak = float(d[d.row_id == "S17lp"].mu_cm2Vs.iloc[0])
    f_t = {
        "Cabello2017 N2O+B (L=24)": _at(d, "Cabello2017", "N2O-RTO+TEOS", VGS_OP) / cab_peak,
        "Okamoto2014 dry+B (L=100)": _at(d, "Okamoto", "dry", VGS_OP) / oka_peak,
        "Soler2017 higher-B (L=12)": _at(d, "Soler", "N2O+TEOS", VGS_OP, 2) / soler_hi_peak,
        "Soler2017 lower-B (L=12)": _at(d, "Soler", "N2O+TEOS", VGS_OP, 1) / soler_lo_peak,
    }
    f_u = {
        "control N2O (20V/30V)": _at(d, "Cabello2017", "N2O-RTO", 20) / _at(d, "Cabello2017", "N2O-RTO", 30),
        "peak = operating (assumed)": 1.0,
    }
    return f_t, f_u


def correction_set(f_t, f_u):
    """g = f_t / f_u 모든 조합"""
    return np.array([a / b for a in f_t.values() for b in f_u.values()])
