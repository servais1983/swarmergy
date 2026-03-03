"""Surveillance en temps réel de la production et consommation d'énergie."""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class EnergyReading:
    """Relevé énergétique instantané d'une alvéole."""

    timestamp: datetime
    production_kw: float  # Production solaire/éolienne
    consumption_kw: float  # Consommation du foyer
    battery_level: float  # Niveau batterie (0.0 - 1.0)
    battery_kw: float  # Puissance batterie (+ charge, - décharge)
    grid_kw: float  # Échange réseau (+ import, - export)
    alveole_id: str

    @property
    def net_balance_kw(self) -> float:
        """Balance nette : production - consommation."""
        return self.production_kw - self.consumption_kw

    @property
    def is_surplus(self) -> bool:
        """Vrai si l'alvéole produit plus qu'elle ne consomme."""
        return self.net_balance_kw > 0

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "alveole_id": self.alveole_id,
            "production_kw": round(self.production_kw, 3),
            "consumption_kw": round(self.consumption_kw, 3),
            "battery_level": round(self.battery_level, 3),
            "battery_kw": round(self.battery_kw, 3),
            "grid_kw": round(self.grid_kw, 3),
            "net_balance_kw": round(self.net_balance_kw, 3),
            "is_surplus": self.is_surplus,
        }


@dataclass
class EnergyStats:
    """Statistiques énergétiques cumulées sur une période."""

    period_start: datetime
    period_end: datetime
    total_production_kwh: float = 0.0
    total_consumption_kwh: float = 0.0
    total_exported_kwh: float = 0.0
    total_imported_kwh: float = 0.0
    self_consumption_rate: float = 0.0  # % d'autoconsommation
    readings_count: int = 0

    def to_dict(self) -> dict:
        return {
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "total_production_kwh": round(self.total_production_kwh, 3),
            "total_consumption_kwh": round(self.total_consumption_kwh, 3),
            "total_exported_kwh": round(self.total_exported_kwh, 3),
            "total_imported_kwh": round(self.total_imported_kwh, 3),
            "self_consumption_rate": round(self.self_consumption_rate, 2),
            "readings_count": self.readings_count,
        }


class EnergyMonitor:
    """Moniteur de production et consommation pour une alvéole Swarmergy."""

    # Seuils de gestion de la batterie
    BATTERY_CHARGE_START = 0.3  # Commence à charger si niveau < 30%
    BATTERY_CHARGE_STOP = 0.9   # Arrête de charger si niveau > 90%
    BATTERY_DISCHARGE_START = 0.6  # Commence à décharger si niveau > 60%
    BATTERY_DISCHARGE_STOP = 0.2   # Arrête de décharger si niveau < 20%

    def __init__(
        self,
        alveole_id: str,
        battery_capacity_kwh: float = 10.0,
        solar_peak_kw: float = 5.0,
    ):
        self.alveole_id = alveole_id
        self.battery_capacity_kwh = battery_capacity_kwh
        self.solar_peak_kw = solar_peak_kw
        self._battery_level = 0.5  # 50% initial
        self._last_reading: Optional[EnergyReading] = None
        self._history: list[EnergyReading] = []
        logger.info(
            "EnergyMonitor initialisé pour %s (batterie: %.1f kWh, solaire: %.1f kWc)",
            alveole_id,
            battery_capacity_kwh,
            solar_peak_kw,
        )

    @property
    def battery_level(self) -> float:
        return self._battery_level

    def record_reading(
        self,
        production_kw: float,
        consumption_kw: float,
        interval_seconds: float = 60.0,
    ) -> EnergyReading:
        """Enregistre un relevé et calcule les flux énergétiques optimaux."""
        if production_kw < 0 or consumption_kw < 0:
            raise ValueError("Les puissances ne peuvent pas être négatives")

        battery_kw = self._compute_battery_action(production_kw, consumption_kw)
        grid_kw = self._compute_grid_exchange(production_kw, consumption_kw, battery_kw)

        # Mise à jour du niveau batterie
        interval_hours = interval_seconds / 3600.0
        delta_kwh = battery_kw * interval_hours
        new_level = self._battery_level + delta_kwh / self.battery_capacity_kwh
        self._battery_level = max(0.0, min(1.0, new_level))

        reading = EnergyReading(
            timestamp=datetime.utcnow(),
            production_kw=production_kw,
            consumption_kw=consumption_kw,
            battery_level=self._battery_level,
            battery_kw=battery_kw,
            grid_kw=grid_kw,
            alveole_id=self.alveole_id,
        )
        self._last_reading = reading
        self._history.append(reading)

        # Garde les 1440 dernières mesures (24h à 1 min d'intervalle)
        if len(self._history) > 1440:
            self._history = self._history[-1440:]

        logger.debug(
            "Relevé %s: prod=%.2fkW conso=%.2fkW batt=%.0f%%",
            self.alveole_id,
            production_kw,
            consumption_kw,
            self._battery_level * 100,
        )
        return reading

    def _compute_battery_action(
        self, production_kw: float, consumption_kw: float
    ) -> float:
        """Calcule la puissance batterie selon la politique de gestion."""
        balance = production_kw - consumption_kw

        if balance > 0:
            # Surplus : charger la batterie si elle n'est pas pleine
            if self._battery_level < self.BATTERY_CHARGE_STOP:
                return min(balance, self.battery_capacity_kwh * 0.2)  # C/5 max
            return 0.0
        else:
            # Déficit : décharger la batterie si elle a assez de charge
            if self._battery_level > self.BATTERY_DISCHARGE_STOP:
                return max(balance, -self.battery_capacity_kwh * 0.2)  # C/5 max
            return 0.0

    def _compute_grid_exchange(
        self, production_kw: float, consumption_kw: float, battery_kw: float
    ) -> float:
        """Calcule l'échange avec le réseau (+import, -export)."""
        return consumption_kw - production_kw + battery_kw

    def get_stats(self, readings: Optional[list[EnergyReading]] = None) -> EnergyStats:
        """Calcule les statistiques sur une liste de relevés (ou l'historique)."""
        data = readings or self._history
        if not data:
            now = datetime.utcnow()
            return EnergyStats(period_start=now, period_end=now)

        stats = EnergyStats(
            period_start=data[0].timestamp,
            period_end=data[-1].timestamp,
            readings_count=len(data),
        )

        interval_h = 1 / 60.0  # On suppose des mesures à la minute
        for r in data:
            stats.total_production_kwh += r.production_kw * interval_h
            stats.total_consumption_kwh += r.consumption_kw * interval_h
            if r.grid_kw < 0:
                stats.total_exported_kwh += abs(r.grid_kw) * interval_h
            else:
                stats.total_imported_kwh += r.grid_kw * interval_h

        if stats.total_production_kwh > 0:
            directly_consumed = stats.total_production_kwh - stats.total_exported_kwh
            stats.self_consumption_rate = min(
                1.0, directly_consumed / stats.total_production_kwh
            )
        return stats

    @property
    def last_reading(self) -> Optional[EnergyReading]:
        return self._last_reading

    @property
    def history(self) -> list[EnergyReading]:
        return list(self._history)
