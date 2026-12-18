// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title SupplyChainTracker
 * @notice On-chain provenance, custody transfer, and status tracking for products
 *         from manufacturer to customer with role-based access control.
 * @dev Uses OpenZeppelin AccessControl, Pausable, and ReentrancyGuard.
 *      Gas-conscious storage packing is used in structs (address + uint64 + enum/bool).
 */
contract SupplyChainTracker is AccessControl, Pausable, ReentrancyGuard {
    // -------------------------------------------------------------------------
    // Roles
    // -------------------------------------------------------------------------
    bytes32 public constant MANUFACTURER_ROLE = keccak256("MANUFACTURER_ROLE");
    bytes32 public constant DISTRIBUTOR_ROLE = keccak256("DISTRIBUTOR_ROLE");
    bytes32 public constant RETAILER_ROLE = keccak256("RETAILER_ROLE");
    bytes32 public constant CUSTOMER_ROLE = keccak256("CUSTOMER_ROLE");

    // -------------------------------------------------------------------------
    // Types
    // -------------------------------------------------------------------------
    enum ProductStatus {
        Manufactured,
        Shipped,
        InTransit,
        Delivered
    }

    struct Product {
        uint256 id;
        string sku;
        string name;
        string batchNumber;
        // Packed slot: 20 + 8 + 1 = 29 bytes
        address manufacturer;
        uint64 createdAt;
        ProductStatus status;
        // Packed slot: 20 + 8 + 1 = 29 bytes
        address currentOwner;
        uint64 updatedAt;
        bool exists;
        string metadataURI;
    }

    struct StatusRecord {
        // Packed slot: 1 + 20 + 8 = 29 bytes
        ProductStatus status;
        address updatedBy;
        uint64 timestamp;
        string location;
        string note;
    }

    struct OwnershipRecord {
        // Packed slot: 20 + 8 = 28 bytes
        address from;
        uint64 timestamp;
        address to;
        string location;
        string note;
    }

    // -------------------------------------------------------------------------
    // State Variables
    // -------------------------------------------------------------------------
    uint256 private _nextProductId = 1;

    mapping(uint256 => Product) private _products;
    mapping(bytes32 => uint256) private _skuToProductId;
    mapping(uint256 => StatusRecord[]) private _statusHistory;
    mapping(uint256 => OwnershipRecord[]) private _ownershipHistory;

    // -------------------------------------------------------------------------
    // Events
    // -------------------------------------------------------------------------
    event ProductCreated(
        uint256 indexed productId,
        string indexed skuIndexed,
        string sku,
        string name,
        string batchNumber,
        address indexed manufacturer,
        uint64 timestamp
    );

    event CustodyTransferred(
        uint256 indexed productId,
        address indexed from,
        address indexed to,
        string location,
        string note,
        uint64 timestamp
    );

    event StatusUpdated(
        uint256 indexed productId,
        ProductStatus indexed oldStatus,
        ProductStatus indexed newStatus,
        address updatedBy,
        string location,
        string note,
        uint64 timestamp
    );

    // -------------------------------------------------------------------------
    // Custom Errors
    // -------------------------------------------------------------------------
    error InvalidAddress();
    error EmptyString(string field);
    error ProductNotFound(uint256 productId);
    error NotProductOwner(uint256 productId, address caller);
    error SelfTransferNotAllowed(address account);
    error RecipientMissingRole(address recipient);
    error InvalidStatusTransition(ProductStatus currentStatus, ProductStatus targetStatus);
    error ProductAlreadyDelivered(uint256 productId);
    error SkuAlreadyRegistered(string sku);

    // -------------------------------------------------------------------------
    // Constructor
    // -------------------------------------------------------------------------
    /**
     * @param admin Address granted DEFAULT_ADMIN_ROLE to manage roles and pause state.
     */
    constructor(address admin) {
        if (admin == address(0)) revert InvalidAddress();
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
    }

    // -------------------------------------------------------------------------
    // Admin Controls
    // -------------------------------------------------------------------------
    function pause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _pause();
    }

    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _unpause();
    }

    // -------------------------------------------------------------------------
    // Core Supply Chain Functions
    // -------------------------------------------------------------------------

    /**
     * @notice Register a new manufactured product on-chain.
     * @dev Only callable by accounts with MANUFACTURER_ROLE.
     */
    function createProduct(
        string calldata sku,
        string calldata name,
        string calldata batchNumber,
        string calldata location,
        string calldata metadataURI
    ) external onlyRole(MANUFACTURER_ROLE) whenNotPaused nonReentrant returns (uint256 productId) {
        if (bytes(sku).length == 0) revert EmptyString("sku");
        if (bytes(name).length == 0) revert EmptyString("name");
        if (bytes(batchNumber).length == 0) revert EmptyString("batchNumber");
        if (bytes(location).length == 0) revert EmptyString("location");

        bytes32 skuHash = keccak256(bytes(sku));
        if (_skuToProductId[skuHash] != 0) revert SkuAlreadyRegistered(sku);

        productId = _nextProductId++;
        uint64 nowTs = uint64(block.timestamp);

        _products[productId] = Product({
            id: productId,
            sku: sku,
            name: name,
            batchNumber: batchNumber,
            manufacturer: msg.sender,
            createdAt: nowTs,
            status: ProductStatus.Manufactured,
            currentOwner: msg.sender,
            updatedAt: nowTs,
            exists: true,
            metadataURI: metadataURI
        });

        _skuToProductId[skuHash] = productId;

        _statusHistory[productId].push(
            StatusRecord({
                status: ProductStatus.Manufactured,
                updatedBy: msg.sender,
                timestamp: nowTs,
                location: location,
                note: "Product manufactured and registered on-chain"
            })
        );

        _ownershipHistory[productId].push(
            OwnershipRecord({
                from: address(0),
                to: msg.sender,
                timestamp: nowTs,
                location: location,
                note: "Initial custody assigned to manufacturer"
            })
        );

        emit ProductCreated(productId, sku, sku, name, batchNumber, msg.sender, nowTs);
        emit StatusUpdated(
            productId,
            ProductStatus.Manufactured,
            ProductStatus.Manufactured,
            msg.sender,
            location,
            "Product manufactured and registered on-chain",
            nowTs
        );
    }

    /**
     * @notice Transfer custody of a product to another registered supply chain participant.
     * @dev Security: Enforces currentOwner check, non-zero recipient, no self-transfer,
     *      recipient role verification, and blocks transfers after final delivery.
     */
    function transferCustody(
        uint256 productId,
        address to,
        string calldata location,
        string calldata note
    ) external whenNotPaused nonReentrant {
        Product storage product = _products[productId];
        if (!product.exists) revert ProductNotFound(productId);
        if (product.currentOwner != msg.sender) revert NotProductOwner(productId, msg.sender);
        if (product.status == ProductStatus.Delivered) revert ProductAlreadyDelivered(productId);
        if (to == address(0)) revert InvalidAddress();
        if (to == msg.sender) revert SelfTransferNotAllowed(msg.sender);
        if (!hasSupplyChainRole(to)) revert RecipientMissingRole(to);
        if (bytes(location).length == 0) revert EmptyString("location");

        address previousOwner = product.currentOwner;
        uint64 nowTs = uint64(block.timestamp);

        product.currentOwner = to;
        product.updatedAt = nowTs;

        _ownershipHistory[productId].push(
            OwnershipRecord({
                from: previousOwner,
                to: to,
                timestamp: nowTs,
                location: location,
                note: note
            })
        );

        emit CustodyTransferred(productId, previousOwner, to, location, note, nowTs);
    }

    /**
     * @notice Advance the lifecycle status of a product.
     * @dev Security: Only the current owner may update status, and transitions must
     *      follow the valid forward state machine:
     *      Manufactured -> Shipped -> InTransit -> Delivered (or Shipped -> Delivered).
     */
    function updateStatus(
        uint256 productId,
        ProductStatus newStatus,
        string calldata location,
        string calldata note
    ) external whenNotPaused nonReentrant {
        Product storage product = _products[productId];
        if (!product.exists) revert ProductNotFound(productId);
        if (product.currentOwner != msg.sender) revert NotProductOwner(productId, msg.sender);
        if (bytes(location).length == 0) revert EmptyString("location");

        ProductStatus oldStatus = product.status;
        if (!_isValidTransition(oldStatus, newStatus)) {
            revert InvalidStatusTransition(oldStatus, newStatus);
        }

        uint64 nowTs = uint64(block.timestamp);
        product.status = newStatus;
        product.updatedAt = nowTs;

        _statusHistory[productId].push(
            StatusRecord({
                status: newStatus,
                updatedBy: msg.sender,
                timestamp: nowTs,
                location: location,
                note: note
            })
        );

        emit StatusUpdated(productId, oldStatus, newStatus, msg.sender, location, note, nowTs);
    }

    // -------------------------------------------------------------------------
    // View & Verification Functions
    // -------------------------------------------------------------------------

    /**
     * @notice Verify a product's authenticity and retrieve its current state and audit counts.
     */
    function verifyAuthenticity(uint256 productId)
        external
        view
        returns (
            bool isAuthentic,
            Product memory product,
            uint256 statusHistoryCount,
            uint256 ownershipHistoryCount
        )
    {
        product = _products[productId];
        isAuthentic = product.exists && product.manufacturer != address(0);
        statusHistoryCount = _statusHistory[productId].length;
        ownershipHistoryCount = _ownershipHistory[productId].length;
    }

    function getProduct(uint256 productId) external view returns (Product memory) {
        if (!_products[productId].exists) revert ProductNotFound(productId);
        return _products[productId];
    }

    function getProductIdBySku(string calldata sku) external view returns (uint256) {
        uint256 productId = _skuToProductId[keccak256(bytes(sku))];
        if (productId == 0) revert ProductNotFound(0);
        return productId;
    }

    function getStatusHistory(uint256 productId) external view returns (StatusRecord[] memory) {
        if (!_products[productId].exists) revert ProductNotFound(productId);
        return _statusHistory[productId];
    }

    function getOwnershipHistory(uint256 productId) external view returns (OwnershipRecord[] memory) {
        if (!_products[productId].exists) revert ProductNotFound(productId);
        return _ownershipHistory[productId];
    }

    function totalProducts() external view returns (uint256) {
        return _nextProductId - 1;
    }

    function hasSupplyChainRole(address account) public view returns (bool) {
        return
            hasRole(MANUFACTURER_ROLE, account) ||
            hasRole(DISTRIBUTOR_ROLE, account) ||
            hasRole(RETAILER_ROLE, account) ||
            hasRole(CUSTOMER_ROLE, account) ||
            hasRole(DEFAULT_ADMIN_ROLE, account);
    }

    // -------------------------------------------------------------------------
    // Internal Helpers
    // -------------------------------------------------------------------------
    function _isValidTransition(
        ProductStatus currentStatus,
        ProductStatus targetStatus
    ) internal pure returns (bool) {
        if (currentStatus == ProductStatus.Manufactured) {
            return targetStatus == ProductStatus.Shipped;
        }
        if (currentStatus == ProductStatus.Shipped) {
            return targetStatus == ProductStatus.InTransit || targetStatus == ProductStatus.Delivered;
        }
        if (currentStatus == ProductStatus.InTransit) {
            return targetStatus == ProductStatus.Delivered;
        }
        return false;
    }
}
