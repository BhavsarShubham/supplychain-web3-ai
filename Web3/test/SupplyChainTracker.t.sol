// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {SupplyChainTracker} from "../src/SupplyChainTracker.sol";

contract SupplyChainTrackerTest is Test {
    SupplyChainTracker internal tracker;

    address internal admin = makeAddr("admin");
    address internal manufacturer = makeAddr("manufacturer");
    address internal distributor = makeAddr("distributor");
    address internal retailer = makeAddr("retailer");
    address internal customer = makeAddr("customer");
    address internal outsider = makeAddr("outsider");

    function setUp() public {
        vm.prank(admin);
        tracker = new SupplyChainTracker(admin);

        vm.startPrank(admin);
        tracker.grantRole(tracker.MANUFACTURER_ROLE(), manufacturer);
        tracker.grantRole(tracker.DISTRIBUTOR_ROLE(), distributor);
        tracker.grantRole(tracker.RETAILER_ROLE(), retailer);
        tracker.grantRole(tracker.CUSTOMER_ROLE(), customer);
        vm.stopPrank();
    }

    // -------------------------------------------------------------------------
    // Role & Constructor Tests
    // -------------------------------------------------------------------------
    function test_ConstructorRevertsOnZeroAdmin() public {
        vm.expectRevert(SupplyChainTracker.InvalidAddress.selector);
        new SupplyChainTracker(address(0));
    }

    function test_RolesAssignedCorrectly() public view {
        assertTrue(tracker.hasRole(tracker.DEFAULT_ADMIN_ROLE(), admin));
        assertTrue(tracker.hasRole(tracker.MANUFACTURER_ROLE(), manufacturer));
        assertTrue(tracker.hasRole(tracker.DISTRIBUTOR_ROLE(), distributor));
        assertTrue(tracker.hasRole(tracker.RETAILER_ROLE(), retailer));
        assertTrue(tracker.hasRole(tracker.CUSTOMER_ROLE(), customer));
        assertFalse(tracker.hasSupplyChainRole(outsider));
    }

    // -------------------------------------------------------------------------
    // Product Creation Tests
    // -------------------------------------------------------------------------
    function test_CreateProductSuccess() public {
        vm.prank(manufacturer);
        uint256 productId = tracker.createProduct(
            "SKU-001",
            "Cold-Chain Vaccine Vial",
            "BATCH-2026-A",
            "Boston Factory",
            "ipfs://bafybeigdyrzt5sfp7udm7hu76uh7y26nf3efuylqabf3oclgtqy55fbzdi"
        );

        assertEq(productId, 1);
        assertEq(tracker.totalProducts(), 1);
        assertEq(tracker.getProductIdBySku("SKU-001"), 1);

        (
            bool isAuthentic,
            SupplyChainTracker.Product memory product,
            uint256 statusCount,
            uint256 ownershipCount
        ) = tracker.verifyAuthenticity(productId);

        assertTrue(isAuthentic);
        assertEq(product.sku, "SKU-001");
        assertEq(product.manufacturer, manufacturer);
        assertEq(product.currentOwner, manufacturer);
        assertEq(uint8(product.status), uint8(SupplyChainTracker.ProductStatus.Manufactured));
        assertEq(statusCount, 1);
        assertEq(ownershipCount, 1);
    }

    function test_CreateProductRevertsForNonManufacturer() public {
        vm.prank(distributor);
        vm.expectRevert();
        tracker.createProduct("SKU-002", "Item", "BATCH-1", "NYC", "");
    }

    function test_CreateProductRevertsOnDuplicateSku() public {
        vm.startPrank(manufacturer);
        tracker.createProduct("SKU-DUP", "Item A", "BATCH-1", "NYC", "");
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.SkuAlreadyRegistered.selector, "SKU-DUP"));
        tracker.createProduct("SKU-DUP", "Item B", "BATCH-2", "NYC", "");
        vm.stopPrank();
    }

    function test_CreateProductRevertsOnEmptyFields() public {
        vm.startPrank(manufacturer);
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.EmptyString.selector, "sku"));
        tracker.createProduct("", "Item", "BATCH-1", "NYC", "");

        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.EmptyString.selector, "name"));
        tracker.createProduct("SKU-1", "", "BATCH-1", "NYC", "");

        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.EmptyString.selector, "batchNumber"));
        tracker.createProduct("SKU-1", "Item", "", "NYC", "");

        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.EmptyString.selector, "location"));
        tracker.createProduct("SKU-1", "Item", "BATCH-1", "", "");
        vm.stopPrank();
    }

    // -------------------------------------------------------------------------
    // Full Lifecycle: Manufacture -> Ship -> Transit -> Deliver
    // -------------------------------------------------------------------------
    function test_FullLifecycleAndCustodyTransfers() public {
        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-FULL", "Medical Sensor", "B-99", "Austin, TX", "");

        // Manufacturer ships and transfers to Distributor
        vm.startPrank(manufacturer);
        tracker.updateStatus(pid, SupplyChainTracker.ProductStatus.Shipped, "Austin Hub", "Loaded on truck");
        tracker.transferCustody(pid, distributor, "Dallas DC", "Handed to regional distributor");
        vm.stopPrank();

        // Distributor marks InTransit and transfers to Retailer
        vm.startPrank(distributor);
        tracker.updateStatus(pid, SupplyChainTracker.ProductStatus.InTransit, "Memphis Air Hub", "En route");
        tracker.transferCustody(pid, retailer, "Chicago Store", "Delivered to retail warehouse");
        vm.stopPrank();

        // Retailer transfers to Customer and marks Delivered
        vm.prank(retailer);
        tracker.transferCustody(pid, customer, "Chicago Storefront", "Customer pickup");

        vm.prank(customer);
        tracker.updateStatus(pid, SupplyChainTracker.ProductStatus.Delivered, "Customer Address", "Signed & received");

        (
            bool isAuthentic,
            SupplyChainTracker.Product memory product,
            uint256 statusCount,
            uint256 ownershipCount
        ) = tracker.verifyAuthenticity(pid);

        assertTrue(isAuthentic);
        assertEq(product.currentOwner, customer);
        assertEq(uint8(product.status), uint8(SupplyChainTracker.ProductStatus.Delivered));
        assertEq(statusCount, 4);
        assertEq(ownershipCount, 4);
    }

    // -------------------------------------------------------------------------
    // Security & Negative Tests
    // -------------------------------------------------------------------------
    function test_TransferCustodyRevertsForNonOwner() public {
        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-OWN", "Widget", "B-1", "LA", "");

        vm.prank(outsider);
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.NotProductOwner.selector, pid, outsider));
        tracker.transferCustody(pid, distributor, "LA", "Hijack attempt");
    }

    function test_TransferCustodyRevertsForUnregisteredRecipient() public {
        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-REC", "Widget", "B-1", "LA", "");

        vm.prank(manufacturer);
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.RecipientMissingRole.selector, outsider));
        tracker.transferCustody(pid, outsider, "LA", "Invalid recipient");
    }

    function test_TransferCustodyRevertsOnSelfTransfer() public {
        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-SELF", "Widget", "B-1", "LA", "");

        vm.prank(manufacturer);
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.SelfTransferNotAllowed.selector, manufacturer));
        tracker.transferCustody(pid, manufacturer, "LA", "Self transfer");
    }

    function test_UpdateStatusRevertsOnInvalidTransition() public {
        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-TR", "Widget", "B-1", "LA", "");

        // Cannot jump directly from Manufactured to Delivered
        vm.prank(manufacturer);
        vm.expectRevert(
            abi.encodeWithSelector(
                SupplyChainTracker.InvalidStatusTransition.selector,
                SupplyChainTracker.ProductStatus.Manufactured,
                SupplyChainTracker.ProductStatus.Delivered
            )
        );
        tracker.updateStatus(pid, SupplyChainTracker.ProductStatus.Delivered, "LA", "Skip");
    }

    function test_PauseBlocksStateChanges() public {
        vm.prank(admin);
        tracker.pause();

        vm.prank(manufacturer);
        vm.expectRevert();
        tracker.createProduct("SKU-PAUSED", "Widget", "B-1", "LA", "");

        vm.prank(admin);
        tracker.unpause();

        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("SKU-PAUSED", "Widget", "B-1", "LA", "");
        assertEq(pid, 1);
    }

    function test_VerifyNonExistentProductReturnsFalse() public view {
        (bool isAuthentic, , uint256 statusCount, uint256 ownershipCount) = tracker.verifyAuthenticity(999);
        assertFalse(isAuthentic);
        assertEq(statusCount, 0);
        assertEq(ownershipCount, 0);
    }

    // -------------------------------------------------------------------------
    // Fuzz Tests
    // -------------------------------------------------------------------------
    function testFuzz_CreateProductAndTransferCustody(
        string calldata sku,
        string calldata name,
        string calldata batchNumber,
        string calldata location
    ) public {
        vm.assume(bytes(sku).length > 0 && bytes(sku).length <= 64);
        vm.assume(bytes(name).length > 0 && bytes(name).length <= 64);
        vm.assume(bytes(batchNumber).length > 0 && bytes(batchNumber).length <= 64);
        vm.assume(bytes(location).length > 0 && bytes(location).length <= 64);

        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct(sku, name, batchNumber, location, "");

        vm.prank(manufacturer);
        tracker.transferCustody(pid, distributor, location, "Fuzz transfer");

        SupplyChainTracker.Product memory p = tracker.getProduct(pid);
        assertEq(p.currentOwner, distributor);
        assertEq(p.manufacturer, manufacturer);
    }

    function testFuzz_RevertUnauthorizedTransfer(address randomCaller) public {
        vm.assume(randomCaller != manufacturer);

        vm.prank(manufacturer);
        uint256 pid = tracker.createProduct("FUZZ-SKU", "Fuzz Item", "B-FUZZ", "Origin", "");

        vm.prank(randomCaller);
        vm.expectRevert(abi.encodeWithSelector(SupplyChainTracker.NotProductOwner.selector, pid, randomCaller));
        tracker.transferCustody(pid, distributor, "Hub", "Unauthorized");
    }
}
