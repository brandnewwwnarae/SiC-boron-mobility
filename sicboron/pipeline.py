"""전체 실행: 데이터 -> GPR -> L=0.5um 비율 -> 20V 보정 -> 물리식 -> 소자 점검 -> 그림"""
import argparse
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning

from . import model, physics, correction
from .device_check import device_check
from .plots import make_figure

# 학습 데이터가 10점뿐이라 커널 하이퍼파라미터가 경계에 붙는 경고가 나옴. 출력이 길어져서 숨김.
warnings.filterwarnings("ignore", category=ConvergenceWarning)

N_SAMPLES = 4000


def run(out_dir="results"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    physics.check_physics()

    d = model.load_data()
    train = d[d.use == "train_peak"]
    gp, sc = model.fit(train)

    # 1) 모델 검증
    cv = model.loo_cv(train)
    print(f"[GPR 학습 {len(train)}점] 채널길이 단위 LOO-CV: MAPE={cv.abs_pct_err.mean():.1f}%, "
          f"95% 포함률={cv.inside_95.mean():.0%}")
    ext = model.external_test(gp, sc, d)
    print("\n[외부 논문 테스트 (학습에 안 쓴 논문)]")
    print(ext.to_string(index=False))

    # 2) L=0.5um 에서 처리/미처리를 같이 뽑아 비율 계산
    s = model.joint_samples(gp, sc, [(physics.L_TARGET, 1), (physics.L_TARGET, 0)], n=N_SAMPLES, seed=1)
    ratio_peak = s[0] / s[1]

    # 3) 20V 보정
    f_t, f_u = correction.retention_factors(d)
    print("\n[20V 유지율 f_t = mu(20V)/mu(피크), 붕소 처리 소자]")
    for k, v in f_t.items():
        print(f"  {k:28s} {v:.2f}")
    print("[대조군 유지율 f_u]")
    for k, v in f_u.items():
        print(f"  {k:28s} {v:.2f}")
    g_set = correction.correction_set(f_t, f_u)
    print(f"보정 배율 g = f_t/f_u: min {g_set.min():.2f}, 중앙 {np.median(g_set):.2f}, max {g_set.max():.2f}")
    g = np.random.default_rng(0).choice(g_set, size=ratio_peak.size)
    ratio_op = ratio_peak * g

    # 4) 물리식
    rows = []
    for label, r in [("before_20V_correction", ratio_peak), ("after_20V_correction", ratio_op)]:
        mu_new = physics.MU_REF * r
        ch, ron, _ = physics.reductions(mu_new)
        rows.append(dict(case=label,
                         ratio_p2_5=model.pct(r)[0], ratio_median=model.pct(r)[1], ratio_p97_5=model.pct(r)[2],
                         mu_median=model.pct(mu_new)[1],
                         channel_red_median=model.pct(ch)[1],
                         ron_red_p2_5=model.pct(ron)[0], ron_red_median=model.pct(ron)[1],
                         ron_red_p97_5=model.pct(ron)[2],
                         prob_reduction_positive=(ron > 0).mean() * 100))
    res = pd.DataFrame(rows)
    print(f"\n[L={physics.L_TARGET} um, 기준 mu={physics.MU_REF:g}, 채널저항 비중 {physics.CH_FRAC:.0%}]")
    print(res.round(2).to_string(index=False))
    res.to_csv(out / "result.csv", index=False)

    # 5) 소자 수준 점검
    dev = device_check()
    print("\n[소자 점검: Soler 2017 Fig.4, VGS=20V, VDS=1V]")
    print(dev.round(2).to_string(index=False))
    dev.to_csv(out / "device_check.csv", index=False)

    make_figure(d, ratio_peak, ratio_op, dev, out / "result.png")
    print(f"\n결과 저장: {out.resolve()}")
    return res, dev


def main():
    ap = argparse.ArgumentParser(description="SiC MOSFET 붕소(BN 확산) 효과 예측")
    ap.add_argument("--out", default="results", help="결과 저장 폴더")
    run(ap.parse_args().out)


if __name__ == "__main__":
    main()
