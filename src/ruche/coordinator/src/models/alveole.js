/**
 * Modèle Mongoose pour une Alvéole (nœud individuel Swarmergy).
 */

const mongoose = require("mongoose");

const energyReadingSchema = new mongoose.Schema(
  {
    timestamp: { type: Date, default: Date.now, index: true },
    production_kw: { type: Number, required: true, min: 0 },
    consumption_kw: { type: Number, required: true, min: 0 },
    battery_level: { type: Number, required: true, min: 0, max: 1 },
    battery_kw: { type: Number, required: true },
    grid_kw: { type: Number, required: true },
    net_balance_kw: { type: Number, required: true },
  },
  { _id: false }
);

const alveoleSchema = new mongoose.Schema(
  {
    alveole_id: {
      type: String,
      required: true,
      unique: true,
      match: /^[a-z0-9-]+$/,
      index: true,
    },
    owner_id: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "User",
      required: true,
    },
    ruche_id: { type: String, required: true, index: true },
    location: {
      address: { type: String },
      city: { type: String },
      postal_code: { type: String },
      latitude: { type: Number },
      longitude: { type: Number },
    },
    specs: {
      battery_capacity_kwh: { type: Number, default: 10.0 },
      solar_peak_kw: { type: Number, default: 5.0 },
      inverter_max_kw: { type: Number, default: 5.0 },
    },
    status: {
      type: String,
      enum: ["online", "offline", "maintenance"],
      default: "offline",
      index: true,
    },
    last_seen: { type: Date },
    last_reading: energyReadingSchema,
    nrg_balance: { type: Number, default: 0 }, // Solde NRGcoin
    created_at: { type: Date, default: Date.now },
  },
  { timestamps: true }
);

alveoleSchema.index({ ruche_id: 1, status: 1 });

alveoleSchema.virtual("is_online").get(function () {
  if (!this.last_seen) return false;
  const fiveMinutesAgo = new Date(Date.now() - 5 * 60 * 1000);
  return this.last_seen > fiveMinutesAgo;
});

alveoleSchema.methods.toPublicJSON = function () {
  return {
    alveole_id: this.alveole_id,
    ruche_id: this.ruche_id,
    location: this.location,
    specs: this.specs,
    status: this.status,
    last_seen: this.last_seen,
    last_reading: this.last_reading,
    nrg_balance: this.nrg_balance,
  };
};

module.exports = mongoose.model("Alveole", alveoleSchema);
