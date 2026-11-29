import numpy as np
from sicboron import physics, model, correction


def test_physics_identity():
    physics.check_physics()


def test_reduction_at_reference_is_zero():
    ch, ron, loss = physics.reductions(physics.MU_REF)
    assert ch == 0 and ron == 0 and loss == 0


def test_ron_reduction_never_exceeds_channel_share():
    _, ron, _ = physics.reductions(np.array([40.0, 400.0, 1e6]))
    assert (ron < physics.CH_FRAC * 100).all()


def test_data_has_expected_rows():
    d = model.load_data()
    assert (d.use == "train_peak").sum() == 10
    assert (d.use == "test_external").sum() == 3


def test_retention_factors_in_range():
    d = model.load_data()
    f_t, f_u = correction.retention_factors(d)
    assert all(0 < v <= 1 for v in f_t.values())
    assert all(0 < v <= 1 for v in f_u.values())
