"""Client MQTT pour la communication de l'alvéole avec la ruche."""

import json
import logging
import time
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class MqttClient:
    """Client MQTT simplifié pour la communication Swarmergy.

    En production, utilise la bibliothèque paho-mqtt.
    Cette implémentation permet de tester sans broker MQTT.
    """

    TOPIC_ENERGY = "swarmergy/alveole/{alveole_id}/energy"
    TOPIC_STATUS = "swarmergy/alveole/{alveole_id}/status"
    TOPIC_COMMAND = "swarmergy/alveole/{alveole_id}/command"

    def __init__(
        self,
        alveole_id: str,
        broker: str = "localhost",
        port: int = 1883,
        username: str = "",
        password: str = "",
    ):
        self.alveole_id = alveole_id
        self.broker = broker
        self.port = port
        self._connected = False
        self._command_handlers: dict[str, Callable] = {}
        self._username = username
        self._password = password

    def connect(self) -> bool:
        """Connexion au broker MQTT. Retourne True si succès."""
        try:
            import paho.mqtt.client as mqtt

            self._client = mqtt.Client(client_id=f"swarmergy-{self.alveole_id}")
            if self._username:
                self._client.username_pw_set(self._username, self._password)
            self._client.on_connect = self._on_connect
            self._client.on_message = self._on_message
            self._client.connect(self.broker, self.port, keepalive=60)
            self._client.loop_start()
            self._connected = True
            logger.info("MQTT connecté à %s:%d", self.broker, self.port)
            return True
        except ImportError:
            logger.warning("paho-mqtt non installé, mode simulation activé")
            self._connected = True  # Simulation
            return True
        except Exception as e:
            logger.error("Erreur connexion MQTT: %s", e)
            return False

    def disconnect(self):
        """Déconnexion du broker MQTT."""
        if hasattr(self, "_client"):
            self._client.loop_stop()
            self._client.disconnect()
        self._connected = False
        logger.info("MQTT déconnecté")

    def publish_energy(self, energy_data: dict) -> bool:
        """Publie les données énergétiques sur le topic MQTT."""
        topic = self.TOPIC_ENERGY.format(alveole_id=self.alveole_id)
        return self._publish(topic, energy_data)

    def publish_status(self, status: dict) -> bool:
        """Publie le statut du Smart Hub."""
        topic = self.TOPIC_STATUS.format(alveole_id=self.alveole_id)
        return self._publish(topic, status)

    def register_command_handler(self, command: str, handler: Callable):
        """Enregistre un gestionnaire pour un type de commande."""
        self._command_handlers[command] = handler
        logger.debug("Handler enregistré pour commande: %s", command)

    def _publish(self, topic: str, data: dict) -> bool:
        if not self._connected:
            logger.warning("MQTT non connecté, message ignoré")
            return False
        try:
            payload = json.dumps(data)
            if hasattr(self, "_client"):
                self._client.publish(topic, payload, qos=1)
            else:
                logger.debug("[SIMULATION] MQTT %s: %s", topic, payload)
            return True
        except Exception as e:
            logger.error("Erreur publication MQTT: %s", e)
            return False

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            topic = self.TOPIC_COMMAND.format(alveole_id=self.alveole_id)
            client.subscribe(topic)
            logger.info("MQTT abonné au topic commandes: %s", topic)
        else:
            logger.error("Échec connexion MQTT, code: %d", rc)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
            command = data.get("command")
            if command and command in self._command_handlers:
                self._command_handlers[command](data)
            else:
                logger.warning("Commande inconnue reçue: %s", command)
        except json.JSONDecodeError:
            logger.error("Message MQTT invalide reçu sur %s", msg.topic)

    @property
    def is_connected(self) -> bool:
        return self._connected
