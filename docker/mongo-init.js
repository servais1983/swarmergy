// Initialisation MongoDB pour Swarmergy
// Ce script crée les index nécessaires au démarrage

db = db.getSiblingDB("swarmergy");

// Collection alveoles
db.createCollection("alveoles");
db.alveoles.createIndex({ alveole_id: 1 }, { unique: true });
db.alveoles.createIndex({ ruche_id: 1, status: 1 });
db.alveoles.createIndex({ owner_id: 1 });

// Collection transactions
db.createCollection("transactions");
db.transactions.createIndex({ tx_id: 1 }, { unique: true });
db.transactions.createIndex({ ruche_id: 1, timestamp: -1 });
db.transactions.createIndex({ from_alveole: 1 });
db.transactions.createIndex({ to_alveole: 1 });

// Collection users
db.createCollection("users");
db.users.createIndex({ email: 1 }, { unique: true });

print("✅ Swarmergy MongoDB initialisé avec succès");
