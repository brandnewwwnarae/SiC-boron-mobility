"""GPR: (채널 길이, 붕소 처리 여부) -> 피크 전계효과 이동도

데이터가 10점뿐이라 큰 모델은 못 쓰고, 불확실성까지 같이 주는 GPR을 사용함.
입력  : log10(채널 길이 L), bn_treated (0/1)
출력  : ln(피크 이동도)
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, DotProduct, WhiteKernel, ConstantKernel as C
from sklearn.preprocessing import StandardScaler

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FEATURES = ["log10_L", "bn_treated"]


def load_data(path=DATA_DIR / "mobility.csv"):
    d = pd.read_csv(path)
    d["log10_L"] = np.log10(d.L_um.astype(float))
    return d


def fit(train):
    sc = StandardScaler().fit(train[FEATURES])
    X, y = sc.transform(train[FEATURES]), np.log(train.mu_cm2Vs.values)
    kernel = (C(1.0) * RBF([1.0] * len(FEATURES), (1e-1, 1e2))
              + C(1.0) * DotProduct(1.0)
              + WhiteKernel(1e-2, (1e-4, 1e-1)))
    gp = GaussianProcessRegressor(kernel, normalize_y=True, n_restarts_optimizer=30, random_state=0).fit(X, y)
    return gp, sc


def predict(gp, sc, rows):
    """rows: (n, 2) 배열 [log10_L, bn_treated]. 평균과 95% 구간 반환 (cm2/V.s)"""
    X = sc.transform(pd.DataFrame(rows, columns=FEATURES))
    m, s = gp.predict(X, return_std=True)
    return np.exp(m), np.exp(m - 2 * s), np.exp(m + 2 * s)


def loo_cv(train):
    """채널 길이 하나씩 빼고 다시 학습해서 빠진 길이를 예측.
    논문이 1편뿐이라 논문 단위 교차검증은 못 하고 채널 길이 단위로 함."""
    out = []
    for L in sorted(train.L_um.unique()):
        tr, te = train[train.L_um != L], train[train.L_um == L]
        gp, sc = fit(tr)
        p, lo, hi = predict(gp, sc, te[FEATURES].values)
        out.append(pd.DataFrame({"L_um": L, "treated": te.bn_treated.values, "true": te.mu_cm2Vs.values,
                                 "pred": p, "lo95": lo, "hi95": hi}))
    r = pd.concat(out)
    r["abs_pct_err"] = (r.pred - r.true).abs() / r.true * 100
    r["inside_95"] = (r.true >= r.lo95) & (r.true <= r.hi95)
    return r


def external_test(gp, sc, d):
    """학습에 안 쓴 다른 논문(Cabello 2017, Okamoto 2014)의 피크 이동도와 비교"""
    ext = d[d.use == "test_external"]
    p, lo, hi = predict(gp, sc, ext[FEATURES].values)
    r = pd.DataFrame(dict(source=ext.source.values, oxide=ext.oxide.values, L_um=ext.L_um.values,
                          treated=ext.bn_treated.values, true=ext.mu_cm2Vs.values,
                          pred=p.round(1), lo95=lo.round(1), hi95=hi.round(1)))
    r["err_pct"] = ((r.pred - r.true) / r.true * 100).round(0)
    return r


def joint_samples(gp, sc, points, n=4000, seed=0):
    """points=[(L_um, treated), ...] 에서 이동도를 같이(결합으로) 뽑음 -> (len(points), n).
    처리/미처리를 따로 뽑으면 공통 오차가 안 상쇄돼서 비율 구간이 부풀려짐."""
    X = sc.transform(pd.DataFrame([[np.log10(L), t] for L, t in points], columns=FEATURES))
    return np.exp(gp.sample_y(X, n_samples=n, random_state=seed))


def pct(a):
    """2.5 / 50 / 97.5 백분위"""
    return np.percentile(a, [2.5, 50, 97.5])
