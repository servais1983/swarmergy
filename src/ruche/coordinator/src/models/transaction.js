/**
 * Modèle Mongoose pour les transactions énergétiques (NRGcoin).
 */

const mongoose = require("mongoose");

const transactionSchema = new mongoose.Schema(
  {
    tx_id: {
      type: String,
      unique: true,
      required: true,
    },
    from_alveole: {
      type: String,
      required: true,
      index: true,
    },
    to_alveole: {
      type: String,
      required: true,
      index: true,
    },
    energy_kwh: {
      type: Number,
      required: true,
      min: 0,
    },
    nrg_amount: {
      type: Number,
      required: true,
      min: 0,
    },
    price_per_kwh: {
      type: Number,
      required: true,
      min: 0,
    },
    status: {
      type: String,
      enum: ["pending", "confirmed", "rejected", "cancelled"],
      default: "pending",
      index: true,
    },
    blockchain_tx_hash: {
      type: String,
      default: null,
    },
    ruche_id: {
      type: String,
      required: true,
      index: true,
    },
    timestamp: {
      type: Date,
      default: Date.now,
      index: true,
    },
    confirmed_at: {
      type: Date,
      default: null,
    },
    metadata: {
      type: mongoose.Schema.Types.Mixed,
      default: {},
    },
  },
  { timestamps: true }
);

transactionSchema.index({ ruche_id: 1, timestamp: -1 });
transactionSchema.index({ from_alveole: 1, timestamp: -1 });
transactionSchema.index({ to_alveole: 1, timestamp: -1 });

transactionSchema.statics.generateTxId = function () {
  return `tx-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
};

transactionSchema.methods.toPublicJSON = function () {
  return {
    tx_id: this.tx_id,
    from_alveole: this.from_alveole,
    to_alveole: this.to_alveole,
    energy_kwh: this.energy_kwh,
    nrg_amount: this.nrg_amount,
    price_per_kwh: this.price_per_kwh,
    status: this.status,
    blockchain_tx_hash: this.blockchain_tx_hash,
    timestamp: this.timestamp,
    confirmed_at: this.confirmed_at,
  };
};

module.exports = mongoose.model("Transaction", transactionSchema);
