/**
 * Middleware d'authentification JWT pour l'API Ruche.
 */

const jwt = require("jsonwebtoken");
const logger = require("../../../common/utils/logger");

const JWT_SECRET = process.env.JWT_SECRET;

if (!JWT_SECRET || JWT_SECRET.length < 32) {
  throw new Error(
    "JWT_SECRET manquant ou trop court (minimum 32 caractères). " +
      "Définissez la variable d'environnement JWT_SECRET."
  );
}

/**
 * Vérifie le token JWT dans le header Authorization.
 * Ajoute req.user si valide.
 */
function authenticate(req, res, next) {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith("Bearer ")) {
    return res.status(401).json({
      error: "Token d'authentification manquant",
      code: "MISSING_TOKEN",
    });
  }

  const token = authHeader.slice(7);
  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    req.user = decoded;
    next();
  } catch (err) {
    if (err.name === "TokenExpiredError") {
      return res.status(401).json({ error: "Token expiré", code: "TOKEN_EXPIRED" });
    }
    logger.warn("Token JWT invalide: %s", err.message);
    return res.status(401).json({ error: "Token invalide", code: "INVALID_TOKEN" });
  }
}

/**
 * Vérifie que l'utilisateur a le rôle requis.
 */
function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user || !roles.includes(req.user.role)) {
      return res.status(403).json({
        error: "Accès refusé : rôle insuffisant",
        code: "FORBIDDEN",
      });
    }
    next();
  };
}

/**
 * Génère un token JWT pour un utilisateur.
 */
function generateToken(user) {
  return jwt.sign(
    {
      id: user._id || user.id,
      email: user.email,
      role: user.role,
    },
    JWT_SECRET,
    { expiresIn: process.env.JWT_EXPIRES_IN || "1d" }
  );
}

module.exports = { authenticate, requireRole, generateToken };
