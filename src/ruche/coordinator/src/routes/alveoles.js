/**
 * Routes CRUD pour les alvéoles.
 */

const express = require("express");
const { body, param, query, validationResult } = require("express-validator");
const Alveole = require("../models/alveole");
const { authenticate, requireRole } = require("../middleware/auth");
const logger = require("../../../../common/utils/logger");

const router = express.Router();

// Toutes les routes nécessitent une authentification
router.use(authenticate);

/**
 * GET /api/v1/alveoles
 * Liste des alvéoles (filtrables par ruche_id, status).
 */
router.get(
  "/",
  [
    query("ruche_id").optional().isString(),
    query("status").optional().isIn(["online", "offline", "maintenance"]),
    query("limit").optional().isInt({ min: 1, max: 100 }).toInt(),
    query("offset").optional().isInt({ min: 0 }).toInt(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { ruche_id, status, limit = 50, offset = 0 } = req.query;
    const filter = {};

    // Les participants ne voient que leurs alvéoles
    if (req.user.role === "participant") {
      filter.owner_id = req.user.id;
    }
    if (ruche_id) filter.ruche_id = ruche_id;
    if (status) filter.status = status;

    try {
      const [alveoles, total] = await Promise.all([
        Alveole.find(filter).skip(offset).limit(limit).sort({ created_at: -1 }),
        Alveole.countDocuments(filter),
      ]);
      return res.json({
        data: alveoles.map((a) => a.toPublicJSON()),
        total,
        limit,
        offset,
      });
    } catch (err) {
      logger.error("Erreur liste alvéoles: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * POST /api/v1/alveoles
 * Enregistre une nouvelle alvéole.
 */
router.post(
  "/",
  [
    body("alveole_id")
      .matches(/^[a-z0-9-]+$/)
      .withMessage("alveole_id: caractères autorisés a-z, 0-9, -"),
    body("ruche_id").notEmpty().withMessage("ruche_id requis"),
    body("location").optional().isObject(),
    body("specs").optional().isObject(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { alveole_id, ruche_id, location, specs } = req.body;
    try {
      const alveole = new Alveole({
        alveole_id,
        ruche_id,
        owner_id: req.user.id,
        location: location || {},
        specs: specs || {},
      });
      await alveole.save();
      logger.info("Alvéole créée: %s (ruche: %s)", alveole_id, ruche_id);
      return res.status(201).json({ data: alveole.toPublicJSON() });
    } catch (err) {
      if (err.code === 11000) {
        return res.status(409).json({
          error: `L'alvéole '${alveole_id}' existe déjà`,
          code: "DUPLICATE_ID",
        });
      }
      logger.error("Erreur création alvéole: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * GET /api/v1/alveoles/:alveole_id
 * Détails d'une alvéole.
 */
router.get(
  "/:alveole_id",
  [param("alveole_id").matches(/^[a-z0-9-]+$/)],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    try {
      const alveole = await Alveole.findOne({ alveole_id: req.params.alveole_id });
      if (!alveole) {
        return res.status(404).json({ error: "Alvéole introuvable", code: "NOT_FOUND" });
      }

      // Les participants ne voient que leurs propres alvéoles
      if (
        req.user.role === "participant" &&
        alveole.owner_id.toString() !== req.user.id
      ) {
        return res.status(403).json({ error: "Accès refusé", code: "FORBIDDEN" });
      }

      return res.json({ data: alveole.toPublicJSON() });
    } catch (err) {
      logger.error("Erreur lecture alvéole: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * PUT /api/v1/alveoles/:alveole_id/reading
 * Mise à jour du dernier relevé énergétique (appelé par le Smart Hub).
 */
router.put(
  "/:alveole_id/reading",
  [
    param("alveole_id").matches(/^[a-z0-9-]+$/),
    body("production_kw").isFloat({ min: 0 }),
    body("consumption_kw").isFloat({ min: 0 }),
    body("battery_level").isFloat({ min: 0, max: 1 }),
    body("battery_kw").isFloat(),
    body("grid_kw").isFloat(),
    body("net_balance_kw").isFloat(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    try {
      const alveole = await Alveole.findOne({ alveole_id: req.params.alveole_id });
      if (!alveole) {
        return res.status(404).json({ error: "Alvéole introuvable", code: "NOT_FOUND" });
      }

      alveole.last_reading = { timestamp: new Date(), ...req.body };
      alveole.last_seen = new Date();
      alveole.status = "online";
      await alveole.save();

      return res.json({ success: true });
    } catch (err) {
      logger.error("Erreur mise à jour relevé: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * DELETE /api/v1/alveoles/:alveole_id
 * Supprime une alvéole (admin uniquement).
 */
router.delete(
  "/:alveole_id",
  requireRole("admin"),
  [param("alveole_id").matches(/^[a-z0-9-]+$/)],
  async (req, res) => {
    try {
      const result = await Alveole.deleteOne({ alveole_id: req.params.alveole_id });
      if (result.deletedCount === 0) {
        return res.status(404).json({ error: "Alvéole introuvable", code: "NOT_FOUND" });
      }
      logger.info("Alvéole supprimée: %s", req.params.alveole_id);
      return res.json({ success: true });
    } catch (err) {
      logger.error("Erreur suppression alvéole: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

module.exports = router;
