/**
 * Modèle Mongoose pour les utilisateurs Swarmergy.
 */

const bcrypt = require("bcryptjs");
const mongoose = require("mongoose");

const userSchema = new mongoose.Schema(
  {
    email: {
      type: String,
      required: true,
      unique: true,
      lowercase: true,
      trim: true,
      match: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
    },
    password_hash: {
      type: String,
      required: true,
      select: false, // N'est jamais retourné par défaut
    },
    name: {
      type: String,
      required: true,
      trim: true,
      maxlength: 100,
    },
    role: {
      type: String,
      enum: ["participant", "admin", "operator"],
      default: "participant",
    },
    alveoles: [
      {
        type: String, // alveole_id
      },
    ],
    nrg_wallet: {
      type: String,
      default: null, // Adresse blockchain
    },
    is_active: {
      type: Boolean,
      default: true,
    },
    last_login: {
      type: Date,
      default: null,
    },
  },
  { timestamps: true }
);

userSchema.pre("save", async function (next) {
  if (!this.isModified("password_hash")) return next();
  this.password_hash = await bcrypt.hash(this.password_hash, 12);
  next();
});

userSchema.methods.checkPassword = async function (plainPassword) {
  return bcrypt.compare(plainPassword, this.password_hash);
};

userSchema.methods.toPublicJSON = function () {
  return {
    id: this._id,
    email: this.email,
    name: this.name,
    role: this.role,
    alveoles: this.alveoles,
    nrg_wallet: this.nrg_wallet,
    created_at: this.createdAt,
  };
};

module.exports = mongoose.model("User", userSchema);
