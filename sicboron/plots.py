import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .physics import MU_REF, CH_FRAC
from .correction import VGS_OP

CURVES = [("Cabello2017", "N2O-RTO", None, "k", "Cabello17 control (N2O, L=24)"),
          ("Cabello2017", "N2O-RTO+TEOS", None, "tab:red", "Cabello17 +B (N2O+TEOS, L=24)"),
          ("Okamoto", "dry", None, "tab:orange", "Okamoto14 +B (dry, L=100)"),
          ("Soler", "N2O+TEOS", 2, "tab:blue", "Soler17 higher B (L=12)"),
          ("Soler", "N2O+TEOS", 1, "tab:cyan", "Soler17 lower B (L=12)")]


def make_figure(d, ratio_peak, ratio_op, dev, path):
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))

    # (1) 게이트 전압별 이동도 곡선
    for src, ox, lvl, c, lab in CURVES:
        s = d[(d.source.str.startswith(src)) & (d.oxide == ox) & (d.measure == "at_vgs")]
        if lvl is not None:
            s = s[s.b_level == lvl]
        s = s.sort_values("vgs_V")
        ax[0].plot(s.vgs_V, s.mu_cm2Vs, "-o", ms=3, c=c, label=lab)
    ax[0].axhline(MU_REF, ls="--", c="gray")
    ax[0].text(31, MU_REF * 1.12, "reference 20", fontsize=8, color="gray")
    ax[0].axvline(VGS_OP, ls=":", c="gray")
    ax[0].set(yscale="log", xlabel="Gate voltage VGS (V)", ylabel="Field-effect mobility (cm2/Vs)",
              title="Mobility vs gate voltage (digitized)")
    ax[0].legend(fontsize=7)

    # (2) 소자 수준: 온도별 온저항 감소율
    for cls, c in [("1.7kV", "tab:blue"), ("4.5kV", "tab:red")]:
        s = dev[dev.voltage_class == cls]
        ax[1].plot(s.T_C, s.ron_reduction_pct, "-o", c=c, label=f"{cls} measured")
    ax[1].axhline(CH_FRAC * 100, ls="--", c="gray")
    ax[1].text(120, 88, "58% = Kimoto 1.2kV channel share\n(these untreated devices are far worse, so not comparable)",
               fontsize=7, color="gray")
    ax[1].set(ylim=(-5, 100), xlabel="Temperature (C)", ylabel="On-resistance reduction by boron (%)",
              title="Device level (Soler 2017, VGS=20 V)")
    ax[1].legend(fontsize=8)

    # (3) 1,200V 추정 분포
    for r, c, lab in [(ratio_peak, "tab:blue", "before 20 V correction (peak)"),
                      (ratio_op, "tab:orange", "after 20 V correction")]:
        red = CH_FRAC * (1 - 1 / r) * 100
        ax[2].hist(red, bins=70, alpha=0.55, color=c, label=f"{lab}: median {np.median(red):.0f}%")
    ax[2].set(xlabel="Total Ron / conduction-loss reduction (%) at L=0.5 um, room temp.",
              ylabel="Posterior samples", title="1,200V estimate")
    ax[2].legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
