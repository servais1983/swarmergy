"""Optimiseur SwarmBrain : coordonne les flux d'énergie entre alvéoles.

Algorithme d'optimisation inspiré de l'intelligence collective des abeilles.
À chaque cycle, l'optimiseur :
  1. Collecte l'état de toutes les alvéoles
  2. Identifie les surplus et déficits
  3. Calcule les échanges optimaux (minimum de pertes, maximum d'autoconsommation)
  4. Publie les recommandations
"""

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class AlveoleState:
    """État instantané d'une alvéole pour l'optimiseur."""

    alveole_id: str
    production_kw: float
    consumption_kw: float
    battery_level: float  # 0.0 - 1.0
    battery_capacity_kwh: float = 10.0

    @property
    def net_kw(self) -> float:
        """Surplus (>0) ou déficit (<0) en kW."""
        return self.production_kw - self.consumption_kw

    @property
    def available_battery_kwh(self) -> float:
        """Énergie disponible dans la batterie."""
        return self.battery_level * self.battery_capacity_kwh

    @property
    def free_battery_kwh(self) -> float:
        """Espace libre dans la batterie."""
        return (1.0 - self.battery_level) * self.battery_capacity_kwh


@dataclass
class ExchangeRecommendation:
    """Recommandation d'échange entre deux alvéoles."""

    from_alveole: str
    to_alveole: str
    energy_kwh: float
    priority: int  # 1 = haute, 3 = basse
    reason: str

    def to_dict(self) -> dict:
        return {
            "from_alveole": self.from_alveole,
            "to_alveole": self.to_alveole,
            "energy_kwh": round(self.energy_kwh, 4),
            "priority": self.priority,
            "reason": self.reason,
        }


class SwarmOptimizer:
    """Optimiseur de flux énergétiques inspiré de l'intelligence en essaim.

    Exemples d'utilisation::

        optimizer = SwarmOptimizer(ruche_id="ruche-louvain-001")
        states = [AlveoleState("a-001", 3.0, 1.5, 0.5), ...]
        recommendations = optimizer.optimize(states)
        for rec in recommendations:
            print(rec.to_dict())
    """

    # Horizons de planification
    EXCHANGE_INTERVAL_HOURS = 0.25  # 15 minutes par cycle

    # Seuils de décision
    MIN_EXCHANGE_KWH = 0.01  # Ne pas faire d'échanges insignifiants
    BATTERY_LOW = 0.2
    BATTERY_HIGH = 0.8

    def __init__(self, ruche_id: str):
        self.ruche_id = ruche_id
        self._cycle_count = 0
        logger.info("SwarmOptimizer initialisé pour ruche %s", ruche_id)

    def optimize(
        self,
        states: list[AlveoleState],
        interval_hours: float = EXCHANGE_INTERVAL_HOURS,
    ) -> list[ExchangeRecommendation]:
        """Calcule les échanges optimaux pour un ensemble d'alvéoles.

        Args:
            states: Liste des états des alvéoles de la ruche.
            interval_hours: Durée du prochain intervalle d'échange.

        Returns:
            Liste de recommandations d'échange triées par priorité.
        """
        self._cycle_count += 1
        if not states:
            return []

        # Sépare producteurs (surplus) et consommateurs (déficit)
        surplus = [s for s in states if s.net_kw > 0]
        deficit = [s for s in states if s.net_kw < 0]

        recommendations = []

        # Étape 1 : Satisfaire les déficits avec les surplus directs
        recommendations.extend(
            self._match_surplus_to_deficit(surplus, deficit, interval_hours)
        )

        # Étape 2 : Charger les batteries depuis les surplus résiduels
        recommendations.extend(
            self._charge_batteries_from_surplus(surplus, states, interval_hours)
        )

        # Étape 3 : Décharger les batteries pour les déficits résiduels
        recommendations.extend(
            self._discharge_batteries_for_deficit(states, deficit, interval_hours)
        )

        # Tri par priorité puis par volume d'échange
        recommendations.sort(key=lambda r: (r.priority, -r.energy_kwh))

        logger.info(
            "Cycle #%d [%s]: %d alvéoles → %d recommandations",
            self._cycle_count,
            self.ruche_id,
            len(states),
            len(recommendations),
        )
        return recommendations

    def _match_surplus_to_deficit(
        self,
        surplus: list[AlveoleState],
        deficit: list[AlveoleState],
        interval_h: float,
    ) -> list[ExchangeRecommendation]:
        """Apparie directement les producteurs avec les consommateurs."""
        recommendations = []
        # Copies des surplus disponibles (en kWh sur l'intervalle)
        available = {s.alveole_id: s.net_kw * interval_h for s in surplus}
        needed = {d.alveole_id: abs(d.net_kw) * interval_h for d in deficit}

        for def_id, need_kwh in needed.items():
            for src_id, avail_kwh in available.items():
                if avail_kwh < self.MIN_EXCHANGE_KWH or need_kwh < self.MIN_EXCHANGE_KWH:
                    continue
                transfer = min(avail_kwh, need_kwh)
                recommendations.append(
                    ExchangeRecommendation(
                        from_alveole=src_id,
                        to_alveole=def_id,
                        energy_kwh=transfer,
                        priority=1,
                        reason="surplus_direct",
                    )
                )
                available[src_id] -= transfer
                need_kwh -= transfer
                if need_kwh <= self.MIN_EXCHANGE_KWH:
                    break

        return recommendations

    def _charge_batteries_from_surplus(
        self,
        surplus: list[AlveoleState],
        all_states: list[AlveoleState],
        interval_h: float,
    ) -> list[ExchangeRecommendation]:
        """Charge les batteries à faible niveau depuis les surplus."""
        recommendations = []
        low_batteries = [
            s for s in all_states
            if s.battery_level < self.BATTERY_LOW and s.free_battery_kwh > self.MIN_EXCHANGE_KWH
        ]

        for src in surplus:
            available_kwh = src.net_kw * interval_h
            for dest in low_batteries:
                if available_kwh < self.MIN_EXCHANGE_KWH:
                    break
                if src.alveole_id == dest.alveole_id:
                    continue
                transfer = min(available_kwh, dest.free_battery_kwh)
                if transfer < self.MIN_EXCHANGE_KWH:
                    continue
                recommendations.append(
                    ExchangeRecommendation(
                        from_alveole=src.alveole_id,
                        to_alveole=dest.alveole_id,
                        energy_kwh=transfer,
                        priority=2,
                        reason="charge_batterie_faible",
                    )
                )
                available_kwh -= transfer

        return recommendations

    def _discharge_batteries_for_deficit(
        self,
        all_states: list[AlveoleState],
        deficit: list[AlveoleState],
        interval_h: float,
    ) -> list[ExchangeRecommendation]:
        """Utilise les batteries à haut niveau pour les déficits."""
        recommendations = []
        high_batteries = [
            s for s in all_states
            if s.battery_level > self.BATTERY_HIGH
            and s.available_battery_kwh > self.MIN_EXCHANGE_KWH
        ]

        for dest in deficit:
            remaining_kwh = abs(dest.net_kw) * interval_h
            for src in high_batteries:
                if remaining_kwh < self.MIN_EXCHANGE_KWH:
                    break
                if src.alveole_id == dest.alveole_id:
                    continue
                transfer = min(remaining_kwh, src.available_battery_kwh * 0.5)
                if transfer < self.MIN_EXCHANGE_KWH:
                    continue
                recommendations.append(
                    ExchangeRecommendation(
                        from_alveole=src.alveole_id,
                        to_alveole=dest.alveole_id,
                        energy_kwh=transfer,
                        priority=3,
                        reason="decharge_batterie_pleine",
                    )
                )
                remaining_kwh -= transfer

        return recommendations

    def get_ruche_summary(self, states: list[AlveoleState]) -> dict:
        """Retourne un résumé de l'état énergétique de la ruche."""
        if not states:
            return {"alveoles": 0}

        total_prod = sum(s.production_kw for s in states)
        total_conso = sum(s.consumption_kw for s in states)
        avg_battery = sum(s.battery_level for s in states) / len(states)
        n_surplus = sum(1 for s in states if s.net_kw > 0)
        n_deficit = sum(1 for s in states if s.net_kw < 0)

        return {
            "ruche_id": self.ruche_id,
            "alveoles": len(states),
            "total_production_kw": round(total_prod, 3),
            "total_consumption_kw": round(total_conso, 3),
            "net_balance_kw": round(total_prod - total_conso, 3),
            "avg_battery_level": round(avg_battery, 3),
            "alveoles_surplus": n_surplus,
            "alveoles_deficit": n_deficit,
            "self_sufficiency": round(min(1.0, total_prod / max(total_conso, 0.001)), 3),
        }
