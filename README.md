<h1 align="center"> Boron Incorporation in SiC MOSFET Gate Oxide </h1>

<p align="center">
Estimating how much boron incorporation lowers channel resistance, on-resistance and conduction loss in a 1,200V 4H-SiC MOSFET.
</p>

<p align="center">
  <img alt="result" title="result" src="asset/result.png" width="900">
</p>

<br>

# 🔬 Architectural Flow

```
Papers (Cabello 2019 / 2017, Okamoto 2014, Soler 2017)
↓
Mobility values read from figures
↓
GPR (channel length, boron treated → peak mobility)
↓
Mobility ratio at L = 0.5 µm
↓
Gate bias correction (peak → 20 V)
↓
Physics model (R_ch ∝ 1/μ)
↓
Reduction in R_ch, R_on, conduction loss (95% interval)
```

No boron study exists for 1,200V devices, only 1.7 / 3.3 / 4.5 kV devices and single-MOSFET mobility papers.
So the mobility gain is predicted from literature data and converted to 1,200V resistance with a device model.

# 🧱 Structures

| | Stack | Purpose |
|:---:|---|---|
| A | Gate / SiO₂ / 4H-SiC | Reference |
| B | Gate / B-doped SiO₂ / 4H-SiC | Boron effect |
| C | Gate / Al₂O₃ / SiO₂ / 4H-SiC | Al₂O₃ effect |
| D | Gate / Al₂O₃ / B-doped SiO₂ / 4H-SiC | Proposed |

The model covers A → B only. Al₂O₃ is not modeled.

# 📄 Dataset

Values were read by hand from figures in the papers. No synthetic data. Reading error is about ±5%.

| Paper | Use | Data |
|---|---|---|
| Cabello 2019 | Training | Peak mobility vs channel length (Fig. 5) |
| Cabello 2017 | Correction, test | Mobility vs gate voltage (Fig. 4a) |
| Okamoto 2014 | Correction, test | Mobility curve, peak 102 |
| Soler 2017 | Correction, device check | Mobility curve (Fig. 3), drain current (Fig. 4) |

`data/mobility.csv`

| use | rows | |
|---|:---:|---|
| `train_peak` | 10 | GPR training |
| `curve` | 34 | gate bias correction |
| `test_external` | 3 | comparison with other papers |

```
row_id  L_um  bn_treated  mu_cm2Vs  err_est
A01     2     0           12.5      1.5
A05     50    0           23.5      1.5
A06     2     1           30.0      1.5
A10     50    1           112.0     1.5
```

# 🤖 Model

* GaussianProcessRegressor (scikit-learn), kernel RBF + DotProduct + WhiteKernel
* Input: log10(L), boron treated (0/1) / Output: ln(peak mobility)
* Treated and untreated mobility at L = 0.5 µm are sampled jointly (4000 draws) and divided

```
mu_new = 20 × ratio
R_ch reduction = (1 − 20 / mu_new) × 100
R_on reduction = 0.58 × (1 − 20 / mu_new) × 100
Conduction loss reduction = R_on reduction   (P = I²R)
```

Reference values (mobility 20, channel share 58%, L = 0.5 µm) are from Kimoto 2022, not DB HiTek data.
Peak mobility is taken at low gate bias, so the ratio is multiplied by μ(20 V) / μ(peak) read from the papers' curves.

# 📊 Result

L = 0.5 µm, room temperature

| | 2.5% | Median | 97.5% |
|---|:---:|:---:|:---:|
| Mobility ratio | 0.81 | 2.02 | 4.66 |
| Mobility after boron (cm²/V·s) | 16 | 40 | 93 |
| R_on / conduction loss reduction | −14% | 29% | 46% |

P(reduction > 0) = 93%. The interval is model uncertainty only.

# ✅ Validation

| Check | Result |
|---|---|
| Leave-one-channel-length-out CV | MAPE 9.5%, 95% coverage 80% |
| Other papers (not in training) | error −45% to +100% |
| Soler 2017 devices, VGS 20 V | boron benefit drops with temperature and voltage class |

R_on reduction by boron, Soler 2017

| | 25°C | 150°C | 300°C |
|---|:---:|:---:|:---:|
| 1.7 kV | 80% | 60% | 32% |
| 4.5 kV | 83% | 20% | 0% |

The device data only checks the trend. These devices have much lower mobility than the reference, so the numbers do not transfer to 1,200V.

# ⚠️ Limitations

* Training data is one paper, 10 points
* Other papers: control 11 vs 22 predicted, N₂O+B 160 vs 88, Okamoto 102 vs 132
* L = 0.5 µm is outside the training range (2 to 50 µm), so the interval is wide
* Mobility 20 and channel share 58% are literature values, gate bias and temperature basis not checked
* Room temperature only
* Vth shift from boron and the Al₂O₃ effect are not modeled
* Source papers add boron by BN diffusion, the proposed process oxidizes B-doped Si
* Boron dose and BN temperature / time could not be used as inputs, so no Grid Search
* Cabello 2019 process conditions (BN 1150°C, 30 min) need to be checked against the paper

# 🚀 Run

```bash
pip install -r requirements.txt
python -m sicboron
pytest
```

Outputs go to `results/`.

# 📁 Structure

```
sicboron/
  model.py          GPR, CV, external test, joint sampling
  correction.py     peak → 20 V correction
  physics.py        R_ch, R_on, conduction loss
  device_check.py   Soler 2017 check
  plots.py          figure
  pipeline.py       run all
data/
  mobility.csv
  soler2017_fig4.csv
  interface_capacitor.csv   Dit data, not used in code
asset/
  result.png
results/
tests/
```

# 📚 References

* Cabello et al., Mater. Sci. Semicond. Process. (2019)
* Cabello et al., Appl. Phys. Lett. (2017)
* Okamoto et al., IEEE Electron Device Lett. (2014)
* Soler et al., Mater. Sci. Forum 897, 537 (2017)
* Kimoto, Proc. Jpn. Acad. Ser. B 98 (2022)
* Wang et al., AIP Adv. 14, 075304 (2024)
* Wang et al., J. Alloys Compd. 1056, 186560 (2026)


# Contributor
Narae Jang (@brandnewwwnarae)
