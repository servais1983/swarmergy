"""Prévisions énergétiques pour la coordination de l'essaim.

Modèles de prévision basés sur :
- L'heure du jour (cycle solaire)
- Les données historiques de consommation
- Les conditions météorologiques (via API externe)
"""

import logging
import math
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


class EnergyForecaster:
    """Prévisions de production et consommation pour une alvéole ou une ruche.

    Utilise un modèle analytique simple basé sur le cycle solaire.
    En production, intégrer TensorFlow/PyTorch et l'API météo.

    Exemples::

        forecaster = EnergyForecaster(solar_peak_kw=5.0, latitude=50.85)
        production = forecaster.forecast_production(hours_ahead=4)
        consumption = forecaster.forecast_consumption(hours_ahead=4)
    """

    # Latitude de référence pour la Belgique (Bruxelles)
    DEFAULT_LATITUDE = 50.85

    def __init__(
        self,
        solar_peak_kw: float = 5.0,
        base_consumption_kw: float = 1.2,
        latitude: float = DEFAULT_LATITUDE,
    ):
        self.solar_peak_kw = solar_peak_kw
        self.base_consumption_kw = base_consumption_kw
        self.latitude = latitude
        self._history: list[tuple[datetime, float, float]] = []
        logger.info(
            "EnergyForecaster initialisé (solaire: %.1fkWc, conso: %.1fkW)",
            solar_peak_kw,
            base_consumption_kw,
        )

    def add_observation(self, production_kw: float, consumption_kw: float):
        """Enregistre une observation réelle pour améliorer les prévisions."""
        self._history.append((datetime.utcnow(), production_kw, consumption_kw))
        # Garde 7 jours d'historique
        cutoff = datetime.utcnow() - timedelta(days=7)
        self._history = [(t, p, c) for t, p, c in self._history if t > cutoff]

    def forecast_production(
        self, hours_ahead: float = 1.0, at_time: Optional[datetime] = None
    ) -> float:
        """Prévision de production solaire (kW) dans n heures.

        Modèle analytique : courbe sinusoïdale adaptée à la latitude belge.
        """
        target = at_time or datetime.utcnow() + timedelta(hours=hours_ahead)
        hour = target.hour + target.minute / 60.0

        # Heures de lever/coucher soleil approximatives pour la Belgique
        # Varie selon la saison : simplifié à une moyenne annuelle
        month = target.month
        sunrise = 5.5 + (1.5 * math.cos(2 * math.pi * (month - 6) / 12))
        sunset = 19.5 + (2.0 * math.sin(2 * math.pi * (month - 3) / 12))

        if not (sunrise <= hour <= sunset):
            return 0.0

        day_length = sunset - sunrise
        solar_angle = math.pi * (hour - sunrise) / day_length
        solar_factor = math.sin(solar_angle)

        # Facteur d'efficacité saisonnier (été +, hiver -)
        seasonal = 0.7 + 0.3 * math.sin(2 * math.pi * (month - 3) / 12)

        production = self.solar_peak_kw * solar_factor * seasonal
        return max(0.0, round(production, 3))

    def forecast_consumption(
        self, hours_ahead: float = 1.0, at_time: Optional[datetime] = None
    ) -> float:
        """Prévision de consommation (kW) dans n heures.

        Profil type d'un foyer belge avec pics matin/soir.
        """
        target = at_time or datetime.utcnow() + timedelta(hours=hours_ahead)
        hour = target.hour + target.minute / 60.0
        weekday = target.weekday()

        # Profil de base
        base = self.base_consumption_kw

        # Pics de consommation
        morning_peak = 1.2 * math.exp(-0.5 * ((hour - 7.5) / 1.0) ** 2)
        lunch_peak = 0.4 * math.exp(-0.5 * ((hour - 12.5) / 0.5) ** 2)
        evening_peak = 1.5 * math.exp(-0.5 * ((hour - 19.0) / 1.5) ** 2)
        night_reduction = -0.3 if 0 <= hour <= 6 else 0

        # Week-end : consommation plus étalée
        weekend_factor = 1.1 if weekday >= 5 else 1.0

        consumption = (base + morning_peak + lunch_peak + evening_peak + night_reduction) * weekend_factor
        return max(0.0, round(consumption, 3))

    def get_24h_forecast(self, resolution_hours: float = 0.5) -> list[dict]:
        """Prévisions pour les 24 prochaines heures.

        Args:
            resolution_hours: Pas de temps en heures (défaut: 30 min).

        Returns:
            Liste de dictionnaires {timestamp, production_kw, consumption_kw, net_kw}.
        """
        forecasts = []
        steps = int(24 / resolution_hours)

        for i in range(steps):
            target = datetime.utcnow() + timedelta(hours=i * resolution_hours)
            prod = self.forecast_production(at_time=target)
            conso = self.forecast_consumption(at_time=target)
            forecasts.append(
                {
                    "timestamp": target.isoformat(),
                    "production_kw": prod,
                    "consumption_kw": conso,
                    "net_kw": round(prod - conso, 3),
                }
            )
        return forecasts

    def estimate_daily_kwh(self, at_date: Optional[datetime] = None) -> dict:
        """Estimation de la production et consommation journalières (kWh)."""
        date = at_date or datetime.utcnow()
        resolution = 0.25  # 15 minutes

        total_prod = 0.0
        total_conso = 0.0
        steps = int(24 / resolution)

        for i in range(steps):
            t = date.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
                hours=i * resolution
            )
            total_prod += self.forecast_production(at_time=t) * resolution
            total_conso += self.forecast_consumption(at_time=t) * resolution

        return {
            "date": date.date().isoformat(),
            "estimated_production_kwh": round(total_prod, 2),
            "estimated_consumption_kwh": round(total_conso, 2),
            "estimated_net_kwh": round(total_prod - total_conso, 2),
        }
