/**
 * Routes d'authentification : inscription, connexion, profil.
 */

const express = require("express");
const { body, validationResult } = require("express-validator");
const User = require("../models/user");
const { generateToken, authenticate } = require("../middleware/auth");
const logger = require("../../../../common/utils/logger");

const router = express.Router();

const validateRegistration = [
  body("email").isEmail().normalizeEmail().withMessage("Email invalide"),
  body("password")
    .isLength({ min: 8 })
    .withMessage("Mot de passe : minimum 8 caractères")
    .matches(/\d/)
    .withMessage("Mot de passe : doit contenir au moins un chiffre"),
  body("name").trim().isLength({ min: 2, max: 100 }).withMessage("Nom : 2-100 caractères"),
];

/**
 * POST /api/v1/auth/register
 * Inscription d'un nouvel utilisateur.
 */
router.post("/register", validateRegistration, async (req, res) => {
  const errors = validationResult(req);
  if (!errors.isEmpty()) {
    return res.status(400).json({ errors: errors.array() });
  }

  const { email, password, name } = req.body;
  try {
    const existing = await User.findOne({ email });
    if (existing) {
      return res.status(409).json({
        error: "Un compte existe déjà avec cet email",
        code: "EMAIL_TAKEN",
      });
    }

    const user = new User({ email, password_hash: password, name });
    await user.save();

    const token = generateToken(user);
    logger.info("Nouvel utilisateur inscrit: %s", email);
    return res.status(201).json({ token, user: user.toPublicJSON() });
  } catch (err) {
    logger.error("Erreur inscription: %s", err.message);
    return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
  }
});

/**
 * POST /api/v1/auth/login
 * Connexion et obtention du token JWT.
 */
router.post(
  "/login",
  [
    body("email").isEmail().normalizeEmail(),
    body("password").notEmpty(),
  ],
  async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json({ errors: errors.array() });
    }

    const { email, password } = req.body;
    try {
      const user = await User.findOne({ email, is_active: true }).select("+password_hash");
      if (!user || !(await user.checkPassword(password))) {
        return res.status(401).json({
          error: "Email ou mot de passe incorrect",
          code: "INVALID_CREDENTIALS",
        });
      }

      user.last_login = new Date();
      await user.save();

      const token = generateToken(user);
      logger.info("Connexion réussie: %s", email);
      return res.json({ token, user: user.toPublicJSON() });
    } catch (err) {
      logger.error("Erreur connexion: %s", err.message);
      return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
    }
  }
);

/**
 * GET /api/v1/auth/me
 * Profil de l'utilisateur connecté.
 */
router.get("/me", authenticate, async (req, res) => {
  try {
    const user = await User.findById(req.user.id);
    if (!user) {
      return res.status(404).json({ error: "Utilisateur introuvable" });
    }
    return res.json({ user: user.toPublicJSON() });
  } catch (err) {
    logger.error("Erreur profil: %s", err.message);
    return res.status(500).json({ error: "Erreur serveur", code: "SERVER_ERROR" });
  }
});

module.exports = router;
