// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title NRGcoin
 * @notice Token ERC-20 pour les échanges d'énergie dans le réseau Swarmergy.
 *         1 NRGcoin représente 0.1 kWh d'énergie renouvelable produite localement.
 *
 * @dev Implémentation simplifiée d'ERC-20 conforme à la norme EIP-20.
 *      Compatible avec les portefeuilles Ethereum standards.
 *      Utilise Proof of Authority (PoA) pour minimiser la consommation énergétique.
 */
contract NRGcoin {
    // ──────────────────────────────────────────────
    // Métadonnées ERC-20
    // ──────────────────────────────────────────────
    string public constant name = "NRGcoin";
    string public constant symbol = "NRG";
    uint8 public constant decimals = 18;

    // ──────────────────────────────────────────────
    // État
    // ──────────────────────────────────────────────
    uint256 private _totalSupply;
    address public immutable owner;  // Coordinateur Swarmergy
    bool private _paused;

    mapping(address => uint256) private _balances;
    mapping(address => mapping(address => uint256)) private _allowances;

    // Adresses des alvéoles autorisées à recevoir des NRG (minting)
    mapping(address => bool) public authorizedProducers;

    // ──────────────────────────────────────────────
    // Événements
    // ──────────────────────────────────────────────
    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner_, address indexed spender, uint256 value);
    event Minted(address indexed producer, uint256 energyWh, uint256 nrgAmount);
    event ProducerAuthorized(address indexed producer, bool authorized);
    event Paused(address by);
    event Unpaused(address by);

    // ──────────────────────────────────────────────
    // Modificateurs
    // ──────────────────────────────────────────────
    modifier onlyOwner() {
        require(msg.sender == owner, "NRGcoin: acces refuse");
        _;
    }

    modifier onlyAuthorized() {
        require(
            authorizedProducers[msg.sender] || msg.sender == owner,
            "NRGcoin: producteur non autorise"
        );
        _;
    }

    modifier whenNotPaused() {
        require(!_paused, "NRGcoin: contrat en pause");
        _;
    }

    // ──────────────────────────────────────────────
    // Constructeur
    // ──────────────────────────────────────────────
    constructor() {
        owner = msg.sender;
        authorizedProducers[msg.sender] = true;
    }

    // ──────────────────────────────────────────────
    // ERC-20 standard
    // ──────────────────────────────────────────────

    function totalSupply() external view returns (uint256) {
        return _totalSupply;
    }

    function balanceOf(address account) external view returns (uint256) {
        return _balances[account];
    }

    function transfer(address to, uint256 amount) external whenNotPaused returns (bool) {
        _transfer(msg.sender, to, amount);
        return true;
    }

    function allowance(address owner_, address spender) external view returns (uint256) {
        return _allowances[owner_][spender];
    }

    function approve(address spender, uint256 amount) external whenNotPaused returns (bool) {
        require(spender != address(0), "NRGcoin: adresse zero");
        _allowances[msg.sender][spender] = amount;
        emit Approval(msg.sender, spender, amount);
        return true;
    }

    function transferFrom(
        address from,
        address to,
        uint256 amount
    ) external whenNotPaused returns (bool) {
        uint256 allowed = _allowances[from][msg.sender];
        require(allowed >= amount, "NRGcoin: solde insufficient (allowance)");
        _allowances[from][msg.sender] = allowed - amount;
        _transfer(from, to, amount);
        return true;
    }

    // ──────────────────────────────────────────────
    // Fonctions Swarmergy spécifiques
    // ──────────────────────────────────────────────

    /**
     * @notice Crée des NRG en récompense de la production d'énergie renouvelable.
     * @param producer  Adresse de l'alvéole productrice.
     * @param energyWh  Énergie produite en Wh.
     */
    function mintForProduction(
        address producer,
        uint256 energyWh
    ) external onlyAuthorized whenNotPaused {
        require(producer != address(0), "NRGcoin: adresse zero");
        require(energyWh > 0, "NRGcoin: energie nulle");

        // 1 Wh = 0.01 NRG (10 NRG par kWh, soit 10^16 wei par Wh)
        uint256 nrgAmount = energyWh * 1e16;

        _totalSupply += nrgAmount;
        _balances[producer] += nrgAmount;

        emit Minted(producer, energyWh, nrgAmount);
        emit Transfer(address(0), producer, nrgAmount);
    }

    /**
     * @notice Autorise ou révoque une alvéole comme producteur.
     */
    function setProducerAuthorized(
        address producer,
        bool authorized
    ) external onlyOwner {
        authorizedProducers[producer] = authorized;
        emit ProducerAuthorized(producer, authorized);
    }

    /**
     * @notice Brûle des NRG pour la consommation d'énergie.
     */
    function burn(uint256 amount) external whenNotPaused {
        require(_balances[msg.sender] >= amount, "NRGcoin: solde insuffisant");
        _balances[msg.sender] -= amount;
        _totalSupply -= amount;
        emit Transfer(msg.sender, address(0), amount);
    }

    /**
     * @notice Pause d'urgence du contrat (admin seulement).
     */
    function pause() external onlyOwner {
        _paused = true;
        emit Paused(msg.sender);
    }

    function unpause() external onlyOwner {
        _paused = false;
        emit Unpaused(msg.sender);
    }

    function paused() external view returns (bool) {
        return _paused;
    }

    // ──────────────────────────────────────────────
    // Interne
    // ──────────────────────────────────────────────

    function _transfer(address from, address to, uint256 amount) internal {
        require(from != address(0), "NRGcoin: adresse zero (source)");
        require(to != address(0), "NRGcoin: adresse zero (destination)");
        require(_balances[from] >= amount, "NRGcoin: solde insuffisant");

        _balances[from] -= amount;
        _balances[to] += amount;
        emit Transfer(from, to, amount);
    }
}
