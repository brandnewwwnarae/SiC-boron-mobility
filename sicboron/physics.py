"""반도체 물리식: 이동도 -> 채널저항 -> 온저항 -> 도통손실

기준값 (Kimoto 2022 1.2kV SiC MOSFET 모델에서 가져온 값, DB하이텍 실측값 아님)
  MU_REF  : 기준 채널 이동도 20 cm2/V.s
  CH_FRAC : 전체 온저항 중 채널저항 비중 58%
  L_TARGET: 채널 길이 0.5 um
"""
import numpy as np

MU_REF = 20.0
CH_FRAC = 0.58
L_TARGET = 0.5


def channel_resistance(mu, L_um=0.5, W_um=1.0, cox_F_cm2=1e-7, vov=10.0):
    """선형 영역 채널저항 R_ch = L / (W * Cox * mu * (Vgs - Vth)).
    mu 말고는 전부 같다고 놓고 R_ch ∝ 1/mu 를 확인하는 용도."""
    return (L_um * 1e-4) / (W_um * 1e-4 * cox_F_cm2 * np.asarray(mu) * vov)


def reductions(mu_new, mu_ref=MU_REF, ch_frac=CH_FRAC):
    """채널저항 / 온저항 / 도통손실 감소율 (%).

    채널저항 감소 = 1 - mu_ref/mu_new
    온저항 감소   = ch_frac * (채널저항 감소)   (채널 외 저항은 그대로)
    도통손실      = I^2 * R 이라 같은 전류에서는 온저항 감소율과 같음
    mu_new < mu_ref 이면 음수(오히려 나빠짐)로 나옴.
    """
    ch = 1 - mu_ref / np.asarray(mu_new, dtype=float)
    return ch * 100, ch_frac * ch * 100, ch_frac * ch * 100


def check_physics():
    """R_ch ∝ 1/mu 와 온저항 식이 코드에서 서로 맞는지 확인"""
    mu = np.array([30.0, 60.0, 120.0])
    r_ratio = channel_resistance(mu) / channel_resistance(MU_REF)
    assert np.allclose(r_ratio, MU_REF / mu), "R_ch ∝ 1/mu 불일치"
    ron_ratio = (1 - CH_FRAC) + CH_FRAC * r_ratio      # R_on,new / R_on,ref
    assert np.allclose((1 - ron_ratio) * 100, reductions(mu)[1]), "온저항 식 불일치"
