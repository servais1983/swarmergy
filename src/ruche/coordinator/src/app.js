/**
 * Serveur principal de la Ruche Swarmergy.
 * API RESTful pour la coordination des alvéoles.
 */

require("dotenv").config();

const express = require("express");
const cors = require("cors");
const helmet = require("helmet");
const morgan = require("morgan");
const rateLimit = require("express-rate-limit");
const mongoose = require("mongoose");

const logger = require("../../../common/utils/logger");
const authRoutes = require("./routes/auth");
const alveolesRoutes = require("./routes/alveoles");
const energyRoutes = require("./routes/energy");

const app = express();

// ──────────────────────────────────────────────
// Sécurité
// ──────────────────────────────────────────────
app.use(helmet());
app.use(
  cors({
    origin: process.env.ALLOWED_ORIGINS?.split(",") || ["http://localhost:3000"],
    credentials: true,
  })
);

const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 200,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Trop de requêtes, réessayez dans 15 minutes" },
});
app.use(limiter);

// ──────────────────────────────────────────────
// Parsing & Logging
// ──────────────────────────────────────────────
app.use(express.json({ limit: "1mb" }));
app.use(express.urlencoded({ extended: false }));
app.use(
  morgan("combined", {
    stream: { write: (msg) => logger.http(msg.trim()) },
  })
);

// ──────────────────────────────────────────────
// Routes
// ──────────────────────────────────────────────
const API_PREFIX = `/api/${process.env.API_VERSION || "v1"}`;

app.use(`${API_PREFIX}/auth`, authRoutes);
app.use(`${API_PREFIX}/alveoles`, alveolesRoutes);
app.use(`${API_PREFIX}/energy`, energyRoutes);

// Health check (pas de rate limit, pas d'auth)
app.get("/health", (_req, res) => {
  res.json({
    status: "ok",
    version: process.env.npm_package_version || "0.1.0",
    uptime: process.uptime(),
    db: mongoose.connection.readyState === 1 ? "connected" : "disconnected",
  });
});

// 404
app.use((_req, res) => {
  res.status(404).json({ error: "Route introuvable", code: "NOT_FOUND" });
});

// Gestionnaire d'erreurs global
// eslint-disable-next-line no-unused-vars
app.use((err, _req, res, _next) => {
  logger.error("Erreur non gérée: %s", err.stack || err.message);
  res.status(500).json({ error: "Erreur serveur interne", code: "SERVER_ERROR" });
});

// ──────────────────────────────────────────────
// Connexion MongoDB et démarrage
// ──────────────────────────────────────────────
async function startServer() {
  const mongoUri =
    process.env.MONGO_URI ||
    `mongodb://${process.env.MONGO_HOST || "localhost"}:${process.env.MONGO_PORT || 27017}/${process.env.MONGO_DB || "swarmergy"}`;

  try {
    await mongoose.connect(mongoUri);
    logger.info("MongoDB connecté: %s", mongoUri.replace(/:[^:@]+@/, ":***@"));
  } catch (err) {
    logger.warn("MongoDB non disponible (%s), démarrage sans base de données", err.message);
  }

  const port = parseInt(process.env.APP_PORT || "3000", 10);
  const server = app.listen(port, () => {
    logger.info("Ruche Swarmergy démarrée sur le port %d", port);
    logger.info("API disponible sur http://localhost:%d%s", port, API_PREFIX);
  });

  // Arrêt propre
  const shutdown = async (signal) => {
    logger.info("Signal %s reçu, arrêt en cours...", signal);
    server.close(async () => {
      await mongoose.disconnect();
      logger.info("Serveur arrêté proprement");
      process.exit(0);
    });
    setTimeout(() => process.exit(1), 10000);
  };

  process.on("SIGTERM", () => shutdown("SIGTERM"));
  process.on("SIGINT", () => shutdown("SIGINT"));

  return server;
}

// Démarre seulement si exécuté directement (pas dans les tests)
if (require.main === module) {
  startServer().catch((err) => {
    logger.error("Impossible de démarrer le serveur: %s", err.message);
    process.exit(1);
  });
}

module.exports = { app, startServer };
