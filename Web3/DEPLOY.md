# Web3 Deployment & Testing Guide (`SupplyChainTracker`)

## 1. Install Foundry Dependencies

From `SupplyChain/Web3/`:

```bash
forge install OpenZeppelin/openzeppelin-contracts@v5.0.2 --no-commit
forge install foundry-rs/forge-std@v1.9.4 --no-commit
```

## 2. Run Unit & Fuzz Tests

```bash
forge test -vvv
```

For gas report:

```bash
forge test --gas-report
```

## 3. Deploy Locally on Anvil

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Start Anvil in a dedicated terminal:
   ```bash
   anvil
   ```
3. Deploy the contract and seed default Anvil accounts (`#1` Manufacturer, `#2` Distributor, `#3` Retailer, `#4` Customer):
   ```bash
   forge script script/DeploySupplyChain.s.sol:DeploySupplyChain --rpc-url http://127.0.0.1:8545 --broadcast
   ```
4. Note the printed `SupplyChainTracker deployed at: 0x...` address for `Backend/.env` and `Frontend/.env`.
5. Export the ABI for the Backend/Frontend if needed:
   ```bash
   forge inspect SupplyChainTracker abi --json > out/SupplyChainTracker.abi.json
   ```

## 4. Deploying to Sepolia Testnet (Later)

1. Fund your deployer wallet with Sepolia ETH.
2. Set `SEPOLIA_RPC_URL`, `PRIVATE_KEY`, and `ETHERSCAN_API_KEY` in `Web3/.env`.
3. Run:
   ```bash
   forge script script/DeploySupplyChain.s.sol:DeploySupplyChain --rpc-url $SEPOLIA_RPC_URL --broadcast --verify
   ```
4. Grant production `MANUFACTURER_ROLE`, `DISTRIBUTOR_ROLE`, `RETAILER_ROLE`, and `CUSTOMER_ROLE` addresses via `cast send` or the Admin UI.
