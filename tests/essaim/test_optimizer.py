"""Tests unitaires pour le SwarmOptimizer."""

import pytest

from src.essaim.swarm_brain.optimizer import (
    AlveoleState,
    ExchangeRecommendation,
    SwarmOptimizer,
)


@pytest.fixture
def optimizer():
    return SwarmOptimizer(ruche_id="ruche-test")


def make_state(id_, prod, conso, batt=0.5, cap=10.0):
    return AlveoleState(
        alveole_id=id_,
        production_kw=prod,
        consumption_kw=conso,
        battery_level=batt,
        battery_capacity_kwh=cap,
    )


class TestAlveoleState:
    def test_net_kw_surplus(self):
        s = make_state("a", 3.0, 1.0)
        assert s.net_kw == pytest.approx(2.0)

    def test_net_kw_deficit(self):
        s = make_state("a", 0.5, 2.0)
        assert s.net_kw == pytest.approx(-1.5)

    def test_available_battery_kwh(self):
        s = make_state("a", 0, 0, batt=0.6, cap=10.0)
        assert s.available_battery_kwh == pytest.approx(6.0)

    def test_free_battery_kwh(self):
        s = make_state("a", 0, 0, batt=0.3, cap=10.0)
        assert s.free_battery_kwh == pytest.approx(7.0)


class TestSwarmOptimizer:
    def test_empty_states(self, optimizer):
        assert optimizer.optimize([]) == []

    def test_no_exchange_needed(self, optimizer):
        """Tout le monde en équilibre : pas d'échanges."""
        states = [make_state(f"a-{i}", 2.0, 2.0) for i in range(3)]
        recs = optimizer.optimize(states)
        # Peut y avoir des échanges batterie mais aucun échange direct
        direct = [r for r in recs if r.reason == "surplus_direct"]
        assert direct == []

    def test_surplus_to_deficit_exchange(self, optimizer):
        """Alvéole avec surplus doit alimenter celle en déficit."""
        states = [
            make_state("producer", 4.0, 1.0),  # +3 kW
            make_state("consumer", 0.5, 3.5),  # -3 kW
        ]
        recs = optimizer.optimize(states, interval_hours=1.0)
        direct = [r for r in recs if r.reason == "surplus_direct"]
        assert len(direct) >= 1
        rec = direct[0]
        assert rec.from_alveole == "producer"
        assert rec.to_alveole == "consumer"
        assert rec.energy_kwh > 0
        assert rec.priority == 1

    def test_charge_low_battery(self, optimizer):
        """Une batterie faible doit être chargée depuis le surplus."""
        states = [
            make_state("producer", 5.0, 1.0, batt=0.5),  # Surplus
            make_state("low_batt", 1.0, 1.0, batt=0.1),  # Batterie faible
        ]
        recs = optimizer.optimize(states, interval_hours=1.0)
        charge = [r for r in recs if r.reason == "charge_batterie_faible"]
        assert len(charge) >= 1

    def test_discharge_full_battery(self, optimizer):
        """Une batterie pleine doit être utilisée pour les déficits."""
        states = [
            make_state("full_batt", 1.0, 1.0, batt=0.95),  # Plein
            make_state("consumer", 0.0, 3.0, batt=0.5),    # Déficit
        ]
        recs = optimizer.optimize(states, interval_hours=1.0)
        discharge = [r for r in recs if r.reason == "decharge_batterie_pleine"]
        assert len(discharge) >= 1

    def test_recommendations_have_positive_kwh(self, optimizer):
        states = [make_state(f"a-{i}", float(i), 2.0) for i in range(5)]
        recs = optimizer.optimize(states)
        for rec in recs:
            assert rec.energy_kwh > 0

    def test_no_self_exchange(self, optimizer):
        """Aucune alvéole ne doit s'échanger de l'énergie avec elle-même."""
        states = [make_state(f"a-{i}", float(i % 2) * 3, 1.5) for i in range(6)]
        recs = optimizer.optimize(states)
        for rec in recs:
            assert rec.from_alveole != rec.to_alveole

    def test_sorted_by_priority(self, optimizer):
        states = [
            make_state("prod", 5.0, 1.0, batt=0.5),
            make_state("cons", 0.0, 3.0, batt=0.5),
            make_state("low", 1.0, 1.0, batt=0.1),
        ]
        recs = optimizer.optimize(states)
        priorities = [r.priority for r in recs]
        assert priorities == sorted(priorities)

    def test_cycle_count_increments(self, optimizer):
        optimizer.optimize([make_state("a", 1.0, 1.0)])
        optimizer.optimize([make_state("a", 1.0, 1.0)])
        assert optimizer._cycle_count == 2

    def test_get_ruche_summary_empty(self, optimizer):
        summary = optimizer.get_ruche_summary([])
        assert summary == {"alveoles": 0}

    def test_get_ruche_summary(self, optimizer):
        states = [
            make_state("a-1", 3.0, 1.0),
            make_state("a-2", 0.5, 2.0),
        ]
        s = optimizer.get_ruche_summary(states)
        assert s["alveoles"] == 2
        assert s["total_production_kw"] == pytest.approx(3.5)
        assert s["total_consumption_kw"] == pytest.approx(3.0)
        assert 0.0 <= s["self_sufficiency"] <= 1.0
