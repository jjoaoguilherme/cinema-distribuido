import pytest

from cinema.domain import SEATS
from cinema.simulation import benchmark, row_masks, simulate


def test_groups_cannot_bridge_gaps_or_rows():
    # Mesma capacidade de 8, mas um retrato contíguo e outro fragmentado.
    contiguous = row_masks(["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"])
    fragmented = row_masks(["A1", "A3", "A5", "A7", "B1", "B3", "B5", "B7"])
    # Para semente 0 o primeiro grupo tem 4 clientes.
    assert simulate(0, contiguous, 1) == (4, 0)
    assert simulate(0, fragmented, 1) == (0, 4)


def test_capacity_and_determinism():
    for seed in range(100):
        admitted, refused = simulate(seed, row_masks(SEATS), 80)
        assert 0 <= admitted <= 48
        assert refused > 0
        assert (admitted, refused) == simulate(seed, row_masks(SEATS), 80)
        assert simulate(seed, (0,) * 6, 80)[0] == 0


def test_parallel_equivalence_with_fragmented_snapshot():
    result = benchmark([s for s in SEATS if s not in ("A2", "B4", "C6")],
                       count=100, groups=30, repeats=1, processes=2)
    assert result["equivalent"]
    assert result["mean_admitted_clients"] <= 45
    assert result["sequential_s"] > 0 and result["parallel_s"] > 0


def test_invalid_snapshot():
    with pytest.raises(ValueError):
        row_masks(["A1", "A1"])
    with pytest.raises(ValueError):
        row_masks(["G1"])
