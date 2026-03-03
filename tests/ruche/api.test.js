/**
 * Tests d'intégration pour l'API Ruche Swarmergy.
 * Utilise jest + supertest avec MongoDB en mémoire.
 */

// Mock mongoose et winston pour les tests
jest.mock("mongoose", () => ({
  connect: jest.fn().mockResolvedValue(undefined),
  disconnect: jest.fn().mockResolvedValue(undefined),
  connection: { readyState: 1 },
  Schema: class Schema {
    constructor() { return this; }
    index() { return this; }
    virtual() { return { get: () => {} }; }
    pre() {}
    methods = {};
    statics = {};
  },
  model: jest.fn().mockReturnValue({}),
  Types: { ObjectId: String },
}));

jest.mock("winston", () => ({
  createLogger: jest.fn().mockReturnValue({
    info: jest.fn(),
    error: jest.fn(),
    warn: jest.fn(),
    debug: jest.fn(),
    http: jest.fn(),
    add: jest.fn(),
  }),
  format: {
    combine: jest.fn(),
    timestamp: jest.fn(),
    errors: jest.fn(),
    json: jest.fn(),
    colorize: jest.fn(),
    printf: jest.fn(fn => fn),
  },
  transports: {
    Console: jest.fn(),
    File: jest.fn(),
  },
}));

// Doit être défini avant le require d'app
process.env.JWT_SECRET = "test_secret_for_jest_testing_minimum_32_chars_long";
process.env.APP_PORT = "0";
process.env.NODE_ENV = "test";

const request = require("supertest");

describe("Health Check", () => {
  let app;

  beforeAll(() => {
    // Import après les mocks
    const module = require("../../src/ruche/coordinator/src/app");
    app = module.app;
  });

  it("GET /health retourne 200 avec statut ok", async () => {
    const res = await request(app).get("/health");
    expect(res.status).toBe(200);
    expect(res.body).toHaveProperty("status", "ok");
    expect(res.body).toHaveProperty("uptime");
  });
});

describe("Routes 404", () => {
  let app;

  beforeAll(() => {
    jest.resetModules();
    process.env.JWT_SECRET = "test_secret_for_jest_testing_minimum_32_chars_long";
    const module = require("../../src/ruche/coordinator/src/app");
    app = module.app;
  });

  it("Retourne 404 pour une route inconnue", async () => {
    const res = await request(app).get("/api/v1/unknown-route");
    expect(res.status).toBe(404);
    expect(res.body).toHaveProperty("code", "NOT_FOUND");
  });
});

describe("Auth Middleware", () => {
  let app;

  beforeAll(() => {
    jest.resetModules();
    process.env.JWT_SECRET = "test_secret_for_jest_testing_minimum_32_chars_long";
    const module = require("../../src/ruche/coordinator/src/app");
    app = module.app;
  });

  it("GET /api/v1/alveoles sans token retourne 401", async () => {
    const res = await request(app).get("/api/v1/alveoles");
    expect(res.status).toBe(401);
    expect(res.body).toHaveProperty("code", "MISSING_TOKEN");
  });

  it("GET /api/v1/alveoles avec token invalide retourne 401", async () => {
    const res = await request(app)
      .get("/api/v1/alveoles")
      .set("Authorization", "Bearer invalid.token.here");
    expect(res.status).toBe(401);
  });
});

describe("JWT Auth Module", () => {
  it("generateToken retourne un string non vide", () => {
    const { generateToken } = require("../../src/ruche/coordinator/src/middleware/auth");
    const fakeUser = { _id: "abc123", email: "test@test.be", role: "participant" };
    const token = generateToken(fakeUser);
    expect(typeof token).toBe("string");
    expect(token.length).toBeGreaterThan(10);
    expect(token.split(".")).toHaveLength(3); // Header.Payload.Signature
  });

  it("requireRole refuse un mauvais rôle", () => {
    const { requireRole } = require("../../src/ruche/coordinator/src/middleware/auth");
    const middleware = requireRole("admin");
    const req = { user: { role: "participant" } };
    const res = {
      status: jest.fn().mockReturnThis(),
      json: jest.fn().mockReturnThis(),
    };
    const next = jest.fn();
    middleware(req, res, next);
    expect(res.status).toHaveBeenCalledWith(403);
    expect(next).not.toHaveBeenCalled();
  });

  it("requireRole accepte le bon rôle", () => {
    const { requireRole } = require("../../src/ruche/coordinator/src/middleware/auth");
    const middleware = requireRole("admin", "operator");
    const req = { user: { role: "admin" } };
    const res = {};
    const next = jest.fn();
    middleware(req, res, next);
    expect(next).toHaveBeenCalledTimes(1);
  });
});
