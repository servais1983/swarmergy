// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./NRGcoin.sol";

/**
 * @title EnergyExchange
 * @notice Marché d'échange d'énergie peer-to-peer entre alvéoles Swarmergy.
 *
 * @dev Les alvéoles proposent de l'énergie à la vente (offres) et les
 *      consommateurs achètent l'énergie disponible. Les paiements sont
 *      effectués en NRGcoin. Toutes les transactions sont enregistrées
 *      sur la blockchain pour une transparence totale.
 */
contract EnergyExchange {
    NRGcoin public immutable nrgToken;
    address public immutable coordinator; // Ruche coordinatrice

    uint256 public constant MIN_ENERGY_WH = 100;    // 100 Wh minimum par échange
    uint256 public constant MAX_PRICE_NRG_PER_KWH = 100e18; // 100 NRG/kWh max

    uint256 private _offerCounter;
    uint256 private _tradeCounter;

    struct EnergyOffer {
        uint256 offerId;
        address seller;        // Alvéole vendeuse
        uint256 energyWh;      // Énergie disponible (Wh)
        uint256 priceNrgPerKwh; // Prix en NRG par kWh
        uint256 expiresAt;     // Timestamp d'expiration
        bool active;
    }

    struct Trade {
        uint256 tradeId;
        uint256 offerId;
        address seller;
        address buyer;
        uint256 energyWh;
        uint256 nrgAmount;
        uint256 timestamp;
    }

    mapping(uint256 => EnergyOffer) public offers;
    mapping(uint256 => Trade) public trades;
    mapping(address => uint256[]) public sellerOffers;
    mapping(address => uint256[]) public buyerTrades;

    // ──────────────────────────────────────────────
    // Événements
    // ──────────────────────────────────────────────
    event OfferCreated(
        uint256 indexed offerId,
        address indexed seller,
        uint256 energyWh,
        uint256 priceNrgPerKwh,
        uint256 expiresAt
    );
    event OfferCancelled(uint256 indexed offerId, address indexed seller);
    event TradeDone(
        uint256 indexed tradeId,
        uint256 indexed offerId,
        address indexed seller,
        address buyer,
        uint256 energyWh,
        uint256 nrgAmount
    );

    // ──────────────────────────────────────────────
    // Modificateurs
    // ──────────────────────────────────────────────
    modifier onlyCoordinator() {
        require(msg.sender == coordinator, "EnergyExchange: acces coordinateur requis");
        _;
    }

    // ──────────────────────────────────────────────
    // Constructeur
    // ──────────────────────────────────────────────
    constructor(address nrgTokenAddress) {
        require(nrgTokenAddress != address(0), "EnergyExchange: adresse NRG invalide");
        nrgToken = NRGcoin(nrgTokenAddress);
        coordinator = msg.sender;
    }

    // ──────────────────────────────────────────────
    // Fonctions publiques
    // ──────────────────────────────────────────────

    /**
     * @notice Crée une offre de vente d'énergie.
     * @param energyWh        Quantité d'énergie à vendre en Wh.
     * @param priceNrgPerKwh  Prix en NRG (18 décimales) par kWh.
     * @param durationSeconds Durée de validité de l'offre.
     */
    function createOffer(
        uint256 energyWh,
        uint256 priceNrgPerKwh,
        uint256 durationSeconds
    ) external returns (uint256) {
        require(energyWh >= MIN_ENERGY_WH, "EnergyExchange: energie minimale non atteinte");
        require(priceNrgPerKwh > 0 && priceNrgPerKwh <= MAX_PRICE_NRG_PER_KWH,
            "EnergyExchange: prix invalide");
        require(durationSeconds >= 60 && durationSeconds <= 86400,
            "EnergyExchange: duree invalide (1min - 24h)");

        uint256 offerId = ++_offerCounter;
        offers[offerId] = EnergyOffer({
            offerId: offerId,
            seller: msg.sender,
            energyWh: energyWh,
            priceNrgPerKwh: priceNrgPerKwh,
            expiresAt: block.timestamp + durationSeconds,
            active: true
        });
        sellerOffers[msg.sender].push(offerId);

        emit OfferCreated(offerId, msg.sender, energyWh, priceNrgPerKwh, block.timestamp + durationSeconds);
        return offerId;
    }

    /**
     * @notice Achète de l'énergie depuis une offre active.
     * @param offerId     Identifiant de l'offre.
     * @param energyWh    Quantité désirée en Wh (≤ offre disponible).
     */
    function buyEnergy(uint256 offerId, uint256 energyWh) external {
        EnergyOffer storage offer = offers[offerId];
        require(offer.active, "EnergyExchange: offre inactive");
        require(block.timestamp < offer.expiresAt, "EnergyExchange: offre expiree");
        require(energyWh >= MIN_ENERGY_WH, "EnergyExchange: achat minimal non atteint");
        require(energyWh <= offer.energyWh, "EnergyExchange: quantite insuffisante");
        require(msg.sender != offer.seller, "EnergyExchange: auto-achat interdit");

        // Calcul du coût en NRG
        // nrgAmount = energyWh / 1000 * priceNrgPerKwh
        uint256 nrgAmount = (energyWh * offer.priceNrgPerKwh) / 1000;
        require(nrgAmount > 0, "EnergyExchange: montant NRG nul");

        // Transfert NRG : acheteur → vendeur
        require(
            nrgToken.transferFrom(msg.sender, offer.seller, nrgAmount),
            "EnergyExchange: transfert NRG echoue"
        );

        // Mise à jour de l'offre
        offer.energyWh -= energyWh;
        if (offer.energyWh == 0) {
            offer.active = false;
        }

        uint256 tradeId = ++_tradeCounter;
        trades[tradeId] = Trade({
            tradeId: tradeId,
            offerId: offerId,
            seller: offer.seller,
            buyer: msg.sender,
            energyWh: energyWh,
            nrgAmount: nrgAmount,
            timestamp: block.timestamp
        });
        buyerTrades[msg.sender].push(tradeId);

        emit TradeDone(tradeId, offerId, offer.seller, msg.sender, energyWh, nrgAmount);
    }

    /**
     * @notice Annule une offre active (vendeur ou coordinateur uniquement).
     */
    function cancelOffer(uint256 offerId) external {
        EnergyOffer storage offer = offers[offerId];
        require(offer.active, "EnergyExchange: offre deja inactive");
        require(
            msg.sender == offer.seller || msg.sender == coordinator,
            "EnergyExchange: acces refuse"
        );
        offer.active = false;
        emit OfferCancelled(offerId, offer.seller);
    }

    /**
     * @notice Annule les offres expirées (maintenance, appelé par coordinateur).
     */
    function cleanExpiredOffers(uint256[] calldata offerIds) external onlyCoordinator {
        for (uint256 i = 0; i < offerIds.length; i++) {
            EnergyOffer storage offer = offers[offerIds[i]];
            if (offer.active && block.timestamp >= offer.expiresAt) {
                offer.active = false;
            }
        }
    }

    // ──────────────────────────────────────────────
    // Vues (lecture seule)
    // ──────────────────────────────────────────────

    function getOffer(uint256 offerId) external view returns (EnergyOffer memory) {
        return offers[offerId];
    }

    function getTrade(uint256 tradeId) external view returns (Trade memory) {
        return trades[tradeId];
    }

    function getSellerOffers(address seller) external view returns (uint256[] memory) {
        return sellerOffers[seller];
    }

    function getBuyerTrades(address buyer) external view returns (uint256[] memory) {
        return buyerTrades[buyer];
    }

    function totalOffers() external view returns (uint256) {
        return _offerCounter;
    }

    function totalTrades() external view returns (uint256) {
        return _tradeCounter;
    }
}
