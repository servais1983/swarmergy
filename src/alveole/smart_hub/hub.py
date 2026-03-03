"""Smart Hub - Cerveau de l'alvéole Swarmergy."""

import logging
import os
import signal
import time
from datetime import datetime
from typing import Optional

from .monitor import EnergyMonitor, EnergyReading
from .mqtt_client import MqttClient

logger = logging.getLogger(__name__)


class SmartHub:
    """Smart Hub : gère le monitoring, l'optimisation et la communication
    d'une alvéole dans le réseau Swarmergy.

    Exemple d'utilisation::

        hub = SmartHub(alveole_id="alveole-001")
        hub.start()  # Démarre la boucle principale

    En production, les mesures proviennent de capteurs réels (compteurs
    intelligents, panneaux solaires, etc.). En développement, elles sont
    simulées.
    """

    def __init__(
        self,
        alveole_id: Optional[str] = None,
        battery_capacity_kwh: float = 10.0,
        solar_peak_kw: float = 5.0,
        update_interval: int = 60,
        mqtt_broker: str = "localhost",
        mqtt_port: int = 1883,
        simulation_mode: bool = True,
    ):
        self.alveole_id = alveole_id or os.getenv("SMART_HUB_ID", "alveole-001")
        self.update_interval = update_interval
        self.simulation_mode = simulation_mode
        self._running = False

        self.monitor = EnergyMonitor(
            alveole_id=self.alveole_id,
            battery_capacity_kwh=battery_capacity_kwh,
            solar_peak_kw=solar_peak_kw,
        )
        self.mqtt = MqttClient(
            alveole_id=self.alveole_id,
            broker=mqtt_broker,
            port=mqtt_port,
            username=os.getenv("MQTT_USERNAME", ""),
            password=os.getenv("MQTT_PASSWORD", ""),
        )
        self._setup_command_handlers()
        logger.info(
            "SmartHub %s initialisé (simulation=%s, intervalle=%ds)",
            self.alveole_id,
            simulation_mode,
            update_interval,
        )

    def start(self):
        """Démarre la boucle principale du Smart Hub."""
        logger.info("Démarrage du Smart Hub %s", self.alveole_id)
        self.mqtt.connect()
        self._publish_status("online")
        self._running = True

        # Gestionnaire d'arrêt propre
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)

        try:
            self._main_loop()
        finally:
            self._shutdown()

    def stop(self):
        """Arrête proprement le Smart Hub."""
        self._running = False

    def _main_loop(self):
        """Boucle principale de collecte et publication des données."""
        while self._running:
            start = time.monotonic()
            try:
                self._cycle()
            except Exception as e:
                logger.error("Erreur dans le cycle de mesure: %s", e)

            elapsed = time.monotonic() - start
            sleep_time = max(0, self.update_interval - elapsed)
            time.sleep(sleep_time)

    def _cycle(self):
        """Exécute un cycle complet : mesure → analyse → publication."""
        production, consumption = self._read_sensors()
        reading = self.monitor.record_reading(
            production_kw=production,
            consumption_kw=consumption,
            interval_seconds=float(self.update_interval),
        )
        self._publish_energy(reading)
        self._log_reading(reading)

    def _read_sensors(self) -> tuple[float, float]:
        """Lit les capteurs (ou simule en mode développement)."""
        if self.simulation_mode:
            return self._simulate_sensors()
        return self._read_real_sensors()

    def _simulate_sensors(self) -> tuple[float, float]:
        """Simule des données réalistes basées sur l'heure du jour."""
        import math
        import random

        hour = datetime.utcnow().hour
        # Production solaire : pic à midi, nul la nuit
        solar_factor = max(0, math.sin(math.pi * (hour - 6) / 12)) if 6 <= hour <= 18 else 0
        production = self.monitor.solar_peak_kw * solar_factor * random.uniform(0.7, 1.0)

        # Consommation : plus élevée le matin et le soir
        base_consumption = 1.2
        morning_peak = 0.8 if 7 <= hour <= 9 else 0
        evening_peak = 1.0 if 18 <= hour <= 22 else 0
        consumption = (base_consumption + morning_peak + evening_peak) * random.uniform(0.8, 1.2)

        return round(production, 3), round(consumption, 3)

    def _read_real_sensors(self) -> tuple[float, float]:
        """Lit les capteurs physiques (à implémenter selon le matériel)."""
        # À implémenter : lecture via Modbus, SMA, SolarEdge, etc.
        raise NotImplementedError(
            "La lecture des capteurs réels doit être implémentée "
            "selon le matériel utilisé (Modbus, SMA, SolarEdge, etc.)"
        )

    def _publish_energy(self, reading: EnergyReading):
        """Publie les données énergétiques via MQTT."""
        self.mqtt.publish_energy(reading.to_dict())

    def _publish_status(self, status: str):
        """Publie le statut du Smart Hub."""
        self.mqtt.publish_status(
            {
                "alveole_id": self.alveole_id,
                "status": status,
                "timestamp": datetime.utcnow().isoformat(),
                "battery_level": round(self.monitor.battery_level, 3),
                "simulation_mode": self.simulation_mode,
            }
        )

    def _log_reading(self, reading: EnergyReading):
        logger.info(
            "[%s] Prod: %.2fkW | Conso: %.2fkW | Batt: %.0f%% | Réseau: %+.2fkW",
            self.alveole_id,
            reading.production_kw,
            reading.consumption_kw,
            reading.battery_level * 100,
            reading.grid_kw,
        )

    def _setup_command_handlers(self):
        """Configure les gestionnaires de commandes MQTT."""
        self.mqtt.register_command_handler("get_status", self._cmd_get_status)
        self.mqtt.register_command_handler("get_stats", self._cmd_get_stats)

    def _cmd_get_status(self, _data: dict):
        self._publish_status("online")

    def _cmd_get_stats(self, _data: dict):
        stats = self.monitor.get_stats()
        self.mqtt.publish_status({"type": "stats", **stats.to_dict()})

    def _handle_shutdown(self, signum, frame):
        logger.info("Signal %d reçu, arrêt en cours...", signum)
        self.stop()

    def _shutdown(self):
        self._publish_status("offline")
        self.mqtt.disconnect()
        logger.info("Smart Hub %s arrêté", self.alveole_id)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    hub = SmartHub(simulation_mode=True, update_interval=5)
    hub.start()
