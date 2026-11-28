from v2x_glosa.v2x import EquipmentAssigner, V2XState, assign_to_nearest, classify


def test_classify_states() -> None:
    assert classify(False, None) is V2XState.NON_V2X
    assert classify(False, "RSU-1") is V2XState.NON_V2X  # felszerelés nélkül a lefedettség nem számít
    assert classify(True, None) is V2XState.OUT_OF_RANGE
    assert classify(True, "RSU-1") is V2XState.IN_RANGE


def test_assign_to_nearest_picks_closer_rsu_in_overlap() -> None:
    positions = {"A": (0.0, 0.0), "B": (300.0, 0.0)}
    coverage = {"A": {"v1": (100.0, 0.0), "v2": (180.0, 0.0)}, "B": {"v2": (180.0, 0.0)}}
    assert assign_to_nearest(coverage, positions) == {"v1": "A", "v2": "B"}


def test_assign_to_nearest_empty() -> None:
    assert assign_to_nearest({"A": {}}, {"A": (0.0, 0.0)}) == {}


def test_equipment_assigner_is_deterministic_and_respects_bounds() -> None:
    vehicles = [f"v{i}" for i in range(1000)]

    def assign(penetration: float, seed: int) -> set[str]:
        calls: list[tuple[str, str]] = []
        assigner = EquipmentAssigner(penetration, seed, "car_v2x", set_type=lambda v, t: calls.append((v, t)))
        assigner.on_departed(vehicles)
        assert {v for v, _ in calls} == assigner.equipped
        return assigner.equipped

    assert assign(0.5, 42) == assign(0.5, 42)  # azonos seed -> azonos felszereltség
    assert assign(0.0, 42) == set()
    assert assign(1.0, 42) == set(vehicles)
    assert 400 < len(assign(0.5, 42)) < 600


def test_equipment_assigner_forgets_arrived() -> None:
    assigner = EquipmentAssigner(1.0, 1, "car_v2x", set_type=lambda v, t: None)
    assigner.on_departed(["a", "b"])
    assigner.on_arrived(["a"])
    assert assigner.equipped == {"b"}
