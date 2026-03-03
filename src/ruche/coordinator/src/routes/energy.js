/**
 * Routes pour les échanges d'énergie et transactions NRGcoin.
 */

const express = require("express");
const { body, param, query, validationResult } = require("express-validator");
const Transaction = require("../models/transaction");
const Alveole = require("../models/alveole");
const { authenticate } = require("../middleware/auth");
const logger = require("../../../../common/utils/logger");

const router = express.Router();

router.use(authenticate);

// Taux de change : 1 kWh = 10 NRGcoin (défaut)
const NRG_PER_KWH = parseFloat(process.env.NRG_PER_KWH || "10");

/**
 * GET /api/v1/energy/transactions
 * Historique des transactions de la ruche (ou de l'utilisateur).
 */
router.get(
  "/transactions",
  [
    query("alveole_id").optional().isString(),
    query("status").optional().isIn(["pending", "confirmed", "rejected", "cancelled"]),
    query("limit").optional().isInt({ min: 1, max: 100 }).toInt(),
    query("offset").optional().isInt({ min: 0 }).toInt(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { alveole_id, status, limit = 50, offset = 0 } = req.query;
    const filter = {};

    if (alveole_id) {
      filter.$or = [{ from_alveole: alveole_id }, { to_alveole: alveole_id }];
    } else if (req.user.role === "participant") {
      // Récupère les alvéoles de l'utilisateur
      const userAlveoles = await Alveole.find({ owner_id: req.user.id }).select("alveole_id");
      const ids = userAlveoles.map((a) => a.alveole_id);
      filter.$or = [{ from_alveole: { $in: ids } }, { to_alveole: { $in: ids } }];
    }

    if (status) filter.status = status;

    try {
      const [transactions, total] = await Promise.all([
        Transaction.find(filter)
          .sort({ timestamp: -1 })
          .skip(offset)
          .limit(limit),
        Transaction.countDocuments(filter),
      ]);
      return res.json({
        data: transactions.map((t) => t.toPublicJSON()),
        total,
        limit,
        offset,
      });
    } catch (err) {
      logger.error("Erreur liste transactions: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * POST /api/v1/energy/exchange
 * Initie un échange d'énergie entre deux alvéoles.
 */
router.post(
  "/exchange",
  [
    body("from_alveole").matches(/^[a-z0-9-]+$/),
    body("to_alveole").matches(/^[a-z0-9-]+$/),
    body("energy_kwh").isFloat({ min: 0.001 }).withMessage("energy_kwh doit être > 0"),
    body("ruche_id").notEmpty(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { from_alveole, to_alveole, energy_kwh, ruche_id } = req.body;

    if (from_alveole === to_alveole) {
      return res.status(400).json({
        error: "from_alveole et to_alveole doivent être différents",
        code: "SAME_ALVEOLE",
      });
    }

    try {
      // Vérifie que l'émetteur appartient à l'utilisateur ou est admin
      const sender = await Alveole.findOne({ alveole_id: from_alveole });
      if (!sender) {
        return res.status(404).json({ error: `Alvéole '${from_alveole}' introuvable` });
      }
      if (
        req.user.role !== "admin" &&
        sender.owner_id.toString() !== req.user.id
      ) {
        return res.status(403).json({ error: "Accès refusé", code: "FORBIDDEN" });
      }

      const receiver = await Alveole.findOne({ alveole_id: to_alveole });
      if (!receiver) {
        return res.status(404).json({ error: `Alvéole '${to_alveole}' introuvable` });
      }

      const nrg_amount = parseFloat((energy_kwh * NRG_PER_KWH).toFixed(6));
      const price_per_kwh = NRG_PER_KWH;

      const tx = new Transaction({
        tx_id: Transaction.generateTxId(),
        from_alveole,
        to_alveole,
        energy_kwh,
        nrg_amount,
        price_per_kwh,
        ruche_id,
        status: "pending",
      });
      await tx.save();

      logger.info(
        "Échange initié: %s → %s (%.3f kWh / %.2f NRG)",
        from_alveole,
        to_alveole,
        energy_kwh,
        nrg_amount
      );
      return res.status(201).json({ data: tx.toPublicJSON() });
    } catch (err) {
      logger.error("Erreur échange énergie: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * GET /api/v1/energy/stats/:ruche_id
 * Statistiques énergétiques d'une ruche.
 */
router.get("/stats/:ruche_id", [param("ruche_id").notEmpty()], async (req, res) => {
  try {
    const { ruche_id } = req.params;
    const since = new Date(Date.now() - 24 * 60 * 60 * 1000); // 24h

    const [alveoles, transactions] = await Promise.all([
      Alveole.find({ ruche_id }),
      Transaction.find({
        ruche_id,
        timestamp: { $gte: since },
        status: "confirmed",
      }),
    ]);

    const online = alveoles.filter((a) => a.status === "online").length;
    const totalProduction = alveoles.reduce(
      (sum, a) => sum + (a.last_reading?.production_kw || 0),
      0
    );
    const totalConsumption = alveoles.reduce(
      (sum, a) => sum + (a.last_reading?.consumption_kw || 0),
      0
    );

    return res.json({
      ruche_id,
      alveoles: { total: alveoles.length, online },
      current_production_kw: parseFloat(totalProduction.toFixed(3)),
      current_consumption_kw: parseFloat(totalConsumption.toFixed(3)),
      net_balance_kw: parseFloat((totalProduction - totalConsumption).toFixed(3)),
      transactions_24h: {
        count: transactions.length,
        total_kwh: parseFloat(
          transactions.reduce((s, t) => s + t.energy_kwh, 0).toFixed(3)
        ),
        total_nrg: parseFloat(
          transactions.reduce((s, t) => s + t.nrg_amount, 0).toFixed(6)
        ),
      },
    });
  } catch (err) {
    logger.error("Erreur stats ruche: %s", err.message);
    return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
  }
});

module.exports = router;
