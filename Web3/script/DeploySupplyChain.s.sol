// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console2} from "forge-std/Script.sol";
import {SupplyChainTracker} from "../src/SupplyChainTracker.sol";

/**
 * @title DeploySupplyChain
 * @notice Deploys SupplyChainTracker and, on local Anvil (chainid 31337),
 *         grants sample roles to default Anvil accounts #1-#4 for immediate testing.
 */
contract DeploySupplyChain is Script {
    // Default Anvil deterministic accounts (#1-#4)
    address internal constant ANVIL_MANUFACTURER = 0x70997970C51812dc3A010C7d01b50e0d17dc79C8;
    address internal constant ANVIL_DISTRIBUTOR = 0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC;
    address internal constant ANVIL_RETAILER = 0x90F79bf6EB2c4f870365E785982E1f101E93b906;
    address internal constant ANVIL_CUSTOMER = 0x15d34AAf54267DB7D7c367839AAf71A00a2C6A65;

    function run() external returns (SupplyChainTracker tracker) {
        uint256 deployerPrivateKey = vm.envUint("PRIVATE_KEY");
        address deployer = vm.addr(deployerPrivateKey);

        vm.startBroadcast(deployerPrivateKey);

        tracker = new SupplyChainTracker(deployer);
        console2.log("SupplyChainTracker deployed at:", address(tracker));
        console2.log("Admin:", deployer);

        // Seed default Anvil accounts with roles only on local chain (31337)
        if (block.chainid == 31337) {
            tracker.grantRole(tracker.MANUFACTURER_ROLE(), ANVIL_MANUFACTURER);
            tracker.grantRole(tracker.DISTRIBUTOR_ROLE(), ANVIL_DISTRIBUTOR);
            tracker.grantRole(tracker.RETAILER_ROLE(), ANVIL_RETAILER);
            tracker.grantRole(tracker.CUSTOMER_ROLE(), ANVIL_CUSTOMER);

            console2.log("Seeded Anvil roles:");
            console2.log("  Manufacturer:", ANVIL_MANUFACTURER);
            console2.log("  Distributor :", ANVIL_DISTRIBUTOR);
            console2.log("  Retailer    :", ANVIL_RETAILER);
            console2.log("  Customer    :", ANVIL_CUSTOMER);
        }

        vm.stopBroadcast();
    }
}
