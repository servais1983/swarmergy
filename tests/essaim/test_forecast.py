"""Tests unitaires pour le module EnergyForecaster."""

import pytest
from datetime import datetime, timezone

from src.essaim.swarm_brain.forecast import EnergyForecaster


@pytest.fixture
def forecaster():
    return EnergyForecaster(solar_peak_kw=5.0, base_consumption_kw=1.2)


class TestEnergyForecaster:
    def test_no_production_at_night(self, forecaster):
        """La production est nulle pendant la nuit."""
        midnight = datetime(2025, 6, 15, 0, 0)
        prod = forecaster.forecast_production(at_time=midnight)
        assert prod == 0.0

    def test_no_production_at_dawn(self, forecaster):
        """La production est nulle avant l'aube."""
        dawn = datetime(2025, 6, 15, 4, 0)
        prod = forecaster.forecast_production(at_time=dawn)
        assert prod == 0.0

    def test_production_at_noon(self, forecaster):
        """La production est maximale autour de midi en été."""
        noon = datetime(2025, 6, 15, 12, 0)
        prod = forecaster.forecast_production(at_time=noon)
        assert prod > 0
        assert prod <= forecaster.solar_peak_kw

    def test_production_winter_lower_than_summer(self, forecaster):
        """La production hivernale est inférieure à la production estivale."""
        noon_summer = datetime(2025, 7, 1, 12, 0)
        noon_winter = datetime(2025, 1, 1, 12, 0)
        summer_prod = forecaster.forecast_production(at_time=noon_summer)
        winter_prod = forecaster.forecast_production(at_time=noon_winter)
        assert summer_prod > winter_prod

    def test_consumption_always_positive(self, forecaster):
        for hour in range(24):
            t = datetime(2025, 6, 15, hour, 0)
            conso = forecaster.forecast_consumption(at_time=t)
            assert conso >= 0

    def test_consumption_peaks_morning_evening(self, forecaster):
        """La consommation est plus élevée le matin et le soir."""
        morning = datetime(2025, 6, 15, 7, 30)
        afternoon = datetime(2025, 6, 15, 14, 0)
        evening = datetime(2025, 6, 15, 19, 0)
        conso_morning = forecaster.forecast_consumption(at_time=morning)
        conso_afternoon = forecaster.forecast_consumption(at_time=afternoon)
        conso_evening = forecaster.forecast_consumption(at_time=evening)
        assert conso_morning > conso_afternoon
        assert conso_evening > conso_afternoon

    def test_24h_forecast_length(self, forecaster):
        """Le forecast 24h avec résolution 0.5h doit retourner 48 points."""
        forecasts = forecaster.get_24h_forecast(resolution_hours=0.5)
        assert len(forecasts) == 48

    def test_24h_forecast_keys(self, forecaster):
        forecasts = forecaster.get_24h_forecast(resolution_hours=1.0)
        for f in forecasts:
            assert "timestamp" in f
            assert "production_kw" in f
            assert "consumption_kw" in f
            assert "net_kw" in f

    def test_estimate_daily_kwh_structure(self, forecaster):
        result = forecaster.estimate_daily_kwh()
        assert "date" in result
        assert "estimated_production_kwh" in result
        assert "estimated_consumption_kwh" in result
        assert "estimated_net_kwh" in result
        assert result["estimated_production_kwh"] >= 0
        assert result["estimated_consumption_kwh"] > 0

    def test_add_observation_updates_history(self, forecaster):
        assert len(forecaster._history) == 0
        forecaster.add_observation(2.0, 1.5)
        assert len(forecaster._history) == 1
