<h1 align="center"> Predicting the Effect of Boron Incorporation in SiC MOSFETs </h1>

<p align="center">
붕소 도입 SiO₂/Al₂O₃ 게이트 절연막의 채널 이동도 향상과 1,200V 소자의 온저항 · 도통손실 감소 예측
</p>

<p align="center">
  <img alt="result" title="result" src="results/result.png" width="900">
</p>

<br>

# 🔬 Architectural Flow
sic-boron-gpr consists of four layers:

1. **Literature Data Extraction** (논문 그래프에서 이동도 값 읽기)
2. **GPR** (채널 길이, 붕소 처리 여부 → 피크 이동도)
3. **Gate-bias Correction** (피크 이동도 → 게이트 20V 이동도)
4. **Physics Model** (이동도 → 채널저항 → 온저항 → 도통손실)

The system enables an end-to-end pipeline:

```
Papers (Cabello 2019 / Cabello 2017 / Okamoto 2014 / Soler 2017)
↓
Mobility values read from figures (data/mobility.csv)
↓
GPR training (input: channel length, boron treated / output: peak mobility)
↓
Mobility ratio at L = 0.5 µm (4000 joint samples)
↓
Gate-bias correction (peak → 20 V)
↓
Physics model (R_ch ∝ 1/μ)
↓
Channel resistance / on-resistance / conduction loss reduction (95% interval)
```

# 🎯 Why
* DB하이텍 1,200V SiC MOSFET에 붕소를 넣은 연구는 없음. 있는 건 1.7kV / 3.3kV / 4.5kV 소자와 이동도 논문뿐
* 전압 등급이 다르면 드리프트 저항 비중이 달라서 다른 등급 결과를 그대로 못 씀
* 그래서 이동도 → 채널저항 → 온저항 순서로 1,200V 조건에 맞게 환산함

# 🧱 Proposed Structure

| 구조 | 적층 | 비교 목적 |
|:---:|---|---|
| A | 게이트 / SiO₂ / 4H-SiC | 기준 |
| B | 게이트 / 붕소 도입 SiO₂ / 4H-SiC | 붕소 효과 |
| C | 게이트 / Al₂O₃ / SiO₂ / 4H-SiC | Al₂O₃ 효과 (붕소 없음) |
| D | 게이트 / Al₂O₃ / 붕소 도입 SiO₂ / 4H-SiC | 제안 구조 |

* 이 코드가 예측하는 건 **A → B (붕소 유무)**. 근거 논문이 전부 이 비교라서 그렇고, Al₂O₃ 효과(C, D)는 모델에 없음

# 📄 Raw Literature
논문 PDF의 그림에서 값을 직접 읽어 CSV로 정리함. 합성 데이터 없음. 읽기 오차 약 ±5%

| 논문 | 용도 | 읽은 데이터 |
|---|---|---|
| Cabello 2019 | 학습 | 채널 길이별 피크 이동도, 붕소 유무 각 5점 (그림 5) |
| Cabello 2017 | 20V 보정, 외부 검증 | 게이트 전압별 이동도 곡선 (그림 4a) |
| Okamoto 2014 | 20V 보정, 외부 검증 | 이동도 곡선, 피크 102 (본문) |
| Soler 2017 | 20V 보정, 소자 점검 | 이동도 곡선 (그림 3), 소자 전류 (그림 4) |

# 🗂 Dataset
`data/mobility.csv` 의 `use` 열

| use | 개수 | 쓰임 |
|---|:---:|---|
| `train_peak` | 10 | GPR 학습 |
| `curve` | 34 | 20V 보정 |
| `test_external` | 3 | 다른 논문과 비교 |

학습 데이터 구조 (일부)

| row_id | L_um | bn_treated | mu_cm2Vs | err_est |
|---|:---:|:---:|:---:|:---:|
| A01 | 2 | 0 | 12.5 | 1.5 |
| A05 | 50 | 0 | 23.5 | 1.5 |
| A06 | 2 | 1 | 30.0 | 1.5 |
| A10 | 50 | 1 | 112.0 | 1.5 |

# 🤖 GPR
* scikit-learn `GaussianProcessRegressor`
* 입력: log10(채널 길이 L), 붕소 처리 여부 (StandardScaler) / 출력: ln(피크 이동도)
* 커널: RBF + DotProduct + WhiteKernel, 초기값 30번 바꿔가며 최적화
* 채널 길이 0.5 µm에서 처리 / 미처리 이동도를 같이 4000번 뽑아 비율 계산 (따로 뽑으면 공통 오차가 안 상쇄됨)

# ⚙️ Physics Model

```
μ_new = 20 × 이동도 비율
채널저항 감소율 = (1 − 20 / μ_new) × 100
온저항 감소율   = 0.58 × (1 − 20 / μ_new) × 100
도통손실 감소율 = 온저항 감소율   (같은 전류에서 P = I²R)
```

* 20 cm²/V·s, 채널저항 비중 58%, 채널 길이 0.5 µm는 Kimoto 2022의 1.2kV SiC MOSFET 기준값. DB하이텍 실제 값이 아님
* 피크 이동도는 낮은 게이트 전압 값이라, 논문 곡선의 μ(20V) / μ(피크)로 보정해서 비율에 곱함

# 📊 Result
L = 0.5 µm, 상온

| 항목 | 2.5% | 중앙값 | 97.5% |
|---|:---:|:---:|:---:|
| 이동도 비율 (처리 / 미처리) | 0.81배 | 2.02배 | 4.66배 |
| 붕소 후 이동도 (cm²/V·s) | 약 16 | 약 40 | 약 93 |
| 온저항 · 도통손실 감소율 | 약 −14% | 약 29% | 약 46% |

* 감소율이 0보다 클 확률 93%
* 2.5% / 97.5%는 예측 분포에서 뽑은 4000개 값의 하위·상위 2.5% 지점. 모델 불확실성만 들어 있고 논문 측정 오차나 기준값 오차는 안 들어 있음

# ✅ Validation

| 방법 | 결과 |
|---|---|
| 채널 길이 하나씩 빼고 맞추는 LOO-CV | 오차 약 9.5%, 95% 구간 포함률 80% |
| 학습에 안 쓴 다른 논문과 비교 | 오차 −45% ~ +100% |
| Soler 2017 소자 데이터 (VGS = 20V, VDS = 1V) | 온도가 오를수록, 고전압 소자일수록 붕소 효과 감소 |

붕소의 온저항 감소율 (Soler 2017)

| 소자 | 25°C | 150°C | 300°C |
|---|:---:|:---:|:---:|
| 1.7kV | 80% | 60% | 32% |
| 4.5kV | 83% | 20% | 0% |

* 소자 데이터는 방향만 확인한 것. 이 소자들은 붕소 없을 때 이동도가 기준(20)보다 훨씬 낮아서 숫자를 1.2kV에 그대로 쓰면 안 됨

실험으로 확인할 것
* B / A 이동도 비율이 예측 구간(0.81~4.66배)에 들어오는지
* D vs C 비교로 Al₂O₃가 있어도 붕소 효과가 유지되는지

# ⚠️ Limitations
1. 학습 데이터가 논문 1편(Cabello 2019), 10점뿐이고 산화막도 NO 하나
2. 다른 논문과 비교하면 오차가 큼. 대조군 실제 11 / 예측 22, N2O+B 실제 160 / 예측 88, Okamoto 실제 102 / 예측 132
3. 채널 길이 0.5 µm는 학습 범위(2~50 µm) 밖 외삽이라 구간이 넓음
4. 20, 58%는 Kimoto 기준값이고 어떤 게이트 전압·온도 조건인지는 아직 확인 못 함. DB하이텍 공개 값은 Rsp ≤ 2.5 mΩ·cm², Vth ≥ 3V (18V) 정도뿐
5. 상온만 봄. 온도 효과는 Soler 소자 데이터로 방향만 확인
6. 붕소에 의한 Vth 변화는 안 넣음 (Vth 같다고 가정). Al₂O₃ 효과도 모델에 없음
7. 근거 논문은 BN 확산으로 붕소를 넣은 소자이고, 제안 공정(B 도핑 Si를 산화)은 붕소를 넣는 방법이 다름. 계면에 붕소가 있을 때의 효과가 같다고 가정함
8. 붕소 농도와 BN 확산 온도·시간은 논문마다 조건이 달라서 입력으로 못 넣음. 그래서 최적 조건을 찾는 Grid Search는 하지 않음 (조건이 처리 / 미처리 두 가지뿐)
9. 그래프에서 눈으로 읽은 값. Cabello 2019 학습 행의 BN 조건(1150°C / 30분)과 산화막 두께는 본문 대조 필요
10. 데이터가 10점뿐이라 커널 하이퍼파라미터가 경계에 붙는 경고가 나옴. 코드에서 숨겨 둠

# 🚀 Run

```bash
pip install -r requirements.txt
python -m sicboron            # 결과는 results/ 에 저장
python -m sicboron --out out  # 저장 폴더 지정
pytest                        # 물리식 / 데이터 확인
```

# 📁 Structure

```
sicboron/
  model.py          GPR 학습, 예측, LOO-CV, 외부 논문 테스트, 결합 샘플링
  correction.py     피크 → 게이트 20V 이동도 보정
  physics.py        채널저항 / 온저항 / 도통손실 식
  device_check.py   Soler 2017 소자 데이터 점검
  plots.py          결과 그림
  pipeline.py       전체 실행
data/
  mobility.csv            논문에서 읽은 이동도
  soler2017_fig4.csv      Soler 2017 Fig. 4 전류값 24개
  interface_capacitor.csv MOS 커패시터 계면 준위(Dit) 데이터 (코드에서는 안 쓰고 참고용)
results/
  result.csv, device_check.csv, result.png
tests/
```

# 📚 References
* Cabello et al. 2019, Mater. Sci. Semicond. Process. (학습 데이터)
* Cabello et al. 2017, Appl. Phys. Lett. / Okamoto et al. 2014, IEEE Electron Device Lett. (외부 테스트, 20V 보정)
* Soler et al. 2017, Mater. Sci. Forum 897, 537 (20V 보정, 소자 점검)
* Kimoto 2022 (기준값: 이동도 20, 채널저항 비중 58%)
* 배경: Wang 2024 (AIP Adv. 14, 075304), Wang 2026 (J. Alloys Compd. 1056, 186560), DB하이텍 TCAD 논문, Losee 2016, Masin
