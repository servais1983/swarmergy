"""Tests unitaires pour le module EnergyMonitor."""

import pytest
from datetime import datetime

from src.alveole.smart_hub.monitor import EnergyMonitor, EnergyReading


@pytest.fixture
def monitor():
    return EnergyMonitor(
        alveole_id="test-001",
        battery_capacity_kwh=10.0,
        solar_peak_kw=5.0,
    )


class TestEnergyMonitor:
    def test_initial_state(self, monitor):
        assert monitor.alveole_id == "test-001"
        assert monitor.battery_capacity_kwh == 10.0
        assert 0.0 <= monitor.battery_level <= 1.0
        assert monitor.last_reading is None
        assert monitor.history == []

    def test_record_reading_basic(self, monitor):
        reading = monitor.record_reading(
            production_kw=3.0,
            consumption_kw=1.5,
            interval_seconds=60.0,
        )
        assert isinstance(reading, EnergyReading)
        assert reading.production_kw == 3.0
        assert reading.consumption_kw == 1.5
        assert reading.alveole_id == "test-001"
        assert reading.net_balance_kw == pytest.approx(1.5, abs=1e-6)
        assert reading.is_surplus is True

    def test_record_reading_deficit(self, monitor):
        reading = monitor.record_reading(
            production_kw=0.5,
            consumption_kw=2.0,
            interval_seconds=60.0,
        )
        assert reading.net_balance_kw == pytest.approx(-1.5, abs=1e-6)
        assert reading.is_surplus is False

    def test_record_reading_negative_raises(self, monitor):
        with pytest.raises(ValueError, match="négatives"):
            monitor.record_reading(production_kw=-1.0, consumption_kw=1.0)

    def test_history_limit(self, monitor):
        """L'historique ne dépasse pas 1440 relevés."""
        for _ in range(1450):
            monitor.record_reading(1.0, 1.0)
        assert len(monitor.history) == 1440

    def test_battery_charges_on_surplus(self, monitor):
        monitor._battery_level = 0.5
        initial_level = monitor.battery_level
        monitor.record_reading(production_kw=5.0, consumption_kw=1.0, interval_seconds=3600)
        assert monitor.battery_level >= initial_level

    def test_battery_discharges_on_deficit(self, monitor):
        monitor._battery_level = 0.9
        initial_level = monitor.battery_level
        monitor.record_reading(production_kw=0.0, consumption_kw=3.0, interval_seconds=3600)
        assert monitor.battery_level <= initial_level

    def test_battery_level_stays_within_bounds(self, monitor):
        # Forçage extrême - production massive
        monitor._battery_level = 0.99
        for _ in range(100):
            monitor.record_reading(production_kw=10.0, consumption_kw=0.0, interval_seconds=3600)
        assert 0.0 <= monitor.battery_level <= 1.0

        # Décharge extrême
        monitor._battery_level = 0.01
        for _ in range(100):
            monitor.record_reading(production_kw=0.0, consumption_kw=10.0, interval_seconds=3600)
        assert 0.0 <= monitor.battery_level <= 1.0

    def test_get_stats_empty(self, monitor):
        stats = monitor.get_stats()
        assert stats.readings_count == 0
        assert stats.total_production_kwh == 0.0

    def test_get_stats_with_readings(self, monitor):
        for _ in range(60):
            monitor.record_reading(production_kw=2.0, consumption_kw=1.0)
        stats = monitor.get_stats()
        assert stats.readings_count == 60
        assert stats.total_production_kwh > 0
        assert 0.0 <= stats.self_consumption_rate <= 1.0

    def test_reading_to_dict(self, monitor):
        reading = monitor.record_reading(production_kw=2.0, consumption_kw=1.0)
        d = reading.to_dict()
        expected_keys = {
            "timestamp", "alveole_id", "production_kw", "consumption_kw",
            "battery_level", "battery_kw", "grid_kw", "net_balance_kw", "is_surplus"
        }
        assert set(d.keys()) >= expected_keys
        assert d["alveole_id"] == "test-001"
        assert d["is_surplus"] is True

    def test_last_reading_updated(self, monitor):
        r1 = monitor.record_reading(1.0, 1.0)
        r2 = monitor.record_reading(2.0, 1.0)
        assert monitor.last_reading is r2
        assert monitor.last_reading is not r1
