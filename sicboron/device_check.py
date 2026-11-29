"""소자 수준 점검: Soler 2017 (Mater. Sci. Forum 897, 537) Fig. 4

붕소 있음/없음 소자의 IDS를 그래프에서 읽어(약 ±5%) 같은 VDS에서 전류비로 온저항 감소율을 계산함.
  온저항 감소율 = (1 - IDS_붕소없음 / IDS_붕소있음) x 100
정량 검증은 아니고, '온도가 오르면 효과가 줄고 고전압 소자일수록 빨리 줄어든다'는 방향만 확인하는 용도.
"""
import pandas as pd
from .model import DATA_DIR


def device_check(vgs=20.0, vds=1.0):
    v = pd.read_csv(DATA_DIR / "soler2017_fig4.csv")
    v = v[(v.vds_V == vds) & (v.vgs_V == vgs)]
    rows = []
    for cls in ["1.7kV", "4.5kV"]:
        for T in [25, 150, 300]:
            sel = v[(v.voltage_class == cls) & (v.T_C == T)]
            b = sel[sel.boron == 1].ids_per_width_mA_mm.iloc[0]
            n = sel[sel.boron == 0].ids_per_width_mA_mm.iloc[0]
            rows.append(dict(voltage_class=cls, T_C=T, current_ratio=b / n, ron_reduction_pct=(1 - n / b) * 100))
    return pd.DataFrame(rows)
