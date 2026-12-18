# SupplyTrack — Web3 & AI Supply Chain Tracking Platform

A production-style Supply Chain Tracking platform where products are tracked from **Manufacturer → Distributor → Retailer → Customer** with immutable on-chain proof of ownership/status (Solidity + Foundry), fast indexed queries (Django 5 + DRF + PostgreSQL), passwordless MetaMask login (EIP-4361 SIWE + JWT), and AI-assisted insights (`scikit-learn`).

---

## 1. Architecture Overview

```text
+-------------------+       EIP-4361 SIWE + JWT        +----------------------+
|   React 18 + TS   | <------------------------------> |  Django 5 + DRF      |
|  Vite + Tailwind  |     REST (Products, Stats, AI)   |  (Gunicorn / WSGI)   |
|  ethers v6        |                                  +----+------------+----+
+---------+---------+                                       |            |
          |                                                 |            |
          | Signed Tx (createProduct,                       | ORM        | Python
          | transferCustody, updateStatus)                  v            v
          v                                          +-----------+  +------------+
+-------------------+    web3.py Event Indexer       | PostgreSQL|  | AI-assist  |
| SupplyChainTracker| -----------------------------> | (pgAdmin) |  | scikit-    |
| (Anvil / Sepolia) |   ProductCreated, StatusUpdated|           |  | learn      |
+-------------------+   CustodyTransferred           +-----------+  +------------+
```

### How the Parts Connect
1. **Web3 (`Web3/`)**: `SupplyChainTracker.sol` enforces roles (`AccessControl`), emergency circuit-breaking (`Pausable`), reentrancy protection (`ReentrancyGuard`), forward-only status transitions, and emits events for every product creation, status update, and custody transfer.
2. **Database (`Database/`)**: Local PostgreSQL (`supplychain_db`) stores indexed products, status timelines, custody transfers, SIWE nonces, user roles, indexer block checkpoints, and AI insight audit logs.
3. **Backend (`Backend/`)**:
   - `wallet_auth`: Passwordless EIP-4361 Sign-In with Ethereum; issues short-lived JWT access tokens (JSON) and rotated refresh tokens (`httpOnly` cookies).
   - `blockchain_indexer`: Syncs `SupplyChainTracker` events into PostgreSQL idempotently via `(tx_hash, log_index)` and scores status updates for anomalies.
   - `products`: Paginated, filtered, cached REST endpoints + live on-chain authenticity verification.
   - `ai_bridge`: Validates inputs via DRF serializers and calls `AI-assist/inference.py`.
4. **AI-assist (`AI-assist/`)**: Generates synthetic training data and trains `RandomForestRegressor` (demand forecast), `RandomForestClassifier` (delivery delay prediction), and `IsolationForest` (status anomaly/fraud detection).
5. **Frontend (`Frontend/`)**: React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query + `ethers` v6. Stores JWT access tokens strictly in memory and triggers `/api/indexer/sync/` after on-chain transactions confirm.

---

## 2. Prerequisites

- **Node.js**: v20+ (`node -v`, `npm -v`)
- **Python**: 3.12 (`python --version`)
- **Foundry**: `forge`, `anvil`, `cast` (`curl -L https://foundry.paradigm.xyz | bash && foundryup`)
- **PostgreSQL**: 15 or 16 running locally on port `5432`
- **pgAdmin 4**: Installed for DB creation and table inspection
- **MetaMask**: Browser extension installed

---

## 3. Step-by-Step Local Setup (In Run Order)

### Step 1: Start Anvil & Deploy Smart Contracts (`Web3/`)

1. Open Terminal 1 and start a local Anvil chain:
   ```bash
   anvil
   ```
   *(Keep this terminal running. Anvil listens on `http://127.0.0.1:8545`, Chain ID `31337`.)*

2. Open Terminal 2 in `SupplyChain/Web3/`:
   ```bash
   cd SupplyChain/Web3
   cp .env.example .env
   forge install OpenZeppelin/openzeppelin-contracts@v5.0.2 --no-commit
   forge install foundry-rs/forge-std@v1.9.4 --no-commit
   forge script script/DeploySupplyChain.s.sol:DeploySupplyChain --rpc-url http://127.0.0.1:8545 --broadcast
   ```
3. Copy the printed `SupplyChainTracker deployed at: 0x...` address (usually `0x5FbDB2315678afecb367f032d93F642f64180aa3` on a fresh Anvil).
4. Note the seeded Anvil dev roles:
   - Account `#0` (`0xf39F...2266`): `ADMIN`
   - Account `#1` (`0x7099...79C8`): `MANUFACTURER`
   - Account `#2` (`0x3C44...93BC`): `DISTRIBUTOR`
   - Account `#3` (`0x90F7...b906`): `RETAILER`
   - Account `#4` (`0x15d3...6A65`): `CUSTOMER`

---

### Step 2: Create PostgreSQL Database in pgAdmin (`Database/`)

1. Open **pgAdmin 4** and connect to your local PostgreSQL server.
2. Create a login role `supplychain_user` (Login = Yes, set a strong local password).
3. Create database `supplychain_db` owned by `supplychain_user`.
4. *(Optional)* Inspect `Database/schema.sql` and `Database/seed.sql` (full pgAdmin instructions are in `Database/PGADMIN_SETUP.md`). Django migrations in Step 3 will create all tables automatically.

---

### Step 3: Train the AI Models (`AI-assist/`)

Before starting the backend (so anomaly scoring works immediately during indexing):

```bash
cd SupplyChain/AI-assist
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1 | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python train.py
```

This generates synthetic datasets in `AI-assist/data/` and saves `.joblib` models to `AI-assist/models/`.

---

### Step 4: Configure `.env` & Run Django Backend (`Backend/`)

```bash
cd SupplyChain/Backend
cp .env.example .env
```

Edit `Backend/.env` and set:
- `DJANGO_SECRET_KEY` (a random 50+ char string)
- `DB_PASSWORD` (matching `supplychain_user` in Step 2)
- `CONTRACT_ADDRESS` (from Step 1)

Then install dependencies, run migrations, and start the backend:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1 | macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -r ../AI-assist/requirements.txt
python manage.py makemigrations wallet_auth products blockchain_indexer ai_bridge
python manage.py migrate
```

Run the server:
- **Linux / macOS (Gunicorn)**:
  ```bash
  gunicorn supplychain_backend.wsgi:application --bind 127.0.0.1:8000 --workers 3
  ```
- **Windows (or local dev)**:
  ```bash
  python manage.py runserver 127.0.0.1:8000
  ```

*(Optional)* Run the continuous blockchain event watcher in another terminal:
```bash
python manage.py index_events --watch --interval 3
```

---

### Step 5: Run the Frontend & Connect MetaMask (`Frontend/`)

1. Configure and start Vite:
   ```bash
   cd SupplyChain/Frontend
   cp .env.example .env
   # Ensure VITE_CONTRACT_ADDRESS matches Step 1
   npm install
   npm run dev
   ```
2. Open `http://localhost:5173` in your browser.
3. **Add Local Anvil Network to MetaMask**:
   - Network Name: `Anvil Local`
   - RPC URL: `http://127.0.0.1:8545`
   - Chain ID: `31337`
   - Currency Symbol: `ETH`
4. Import Anvil Account `#1` (Manufacturer) or `#0` (Admin) private key into MetaMask for testing.
5. Click **Connect MetaMask** and sign the EIP-4361 SIWE message.

---

## 4. Running Tests

- **Smart Contract Tests (Unit + Fuzz)**:
  ```bash
  cd SupplyChain/Web3
  forge test -vvv
  ```
- **Django Backend Tests**:
  ```bash
  cd SupplyChain/Backend
  python manage.py test
  ```
- **AI-assist Unit Tests**:
  ```bash
  cd SupplyChain/AI-assist
  python -m unittest discover -s tests -v
  ```

---

## 5. Deploying to Sepolia Testnet (Later)

1. Set `SEPOLIA_RPC_URL`, `PRIVATE_KEY`, and `ETHERSCAN_API_KEY` in `Web3/.env`.
2. Deploy & verify:
   ```bash
   forge script script/DeploySupplyChain.s.sol:DeploySupplyChain --rpc-url $SEPOLIA_RPC_URL --broadcast --verify
   ```
3. Update `CHAIN_ID=11155111`, `WEB3_RPC_URL`, and `CONTRACT_ADDRESS` in `Backend/.env`, and `VITE_CHAIN_ID=11155111` + `VITE_CONTRACT_ADDRESS` in `Frontend/.env`.
4. Set `DJANGO_DEBUG=False`, `JWT_COOKIE_SECURE=True`, and your HTTPS domain in `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` / `SIWE_DOMAIN`.

---

## 6. Common Errors & Fixes

| Error | Cause | Fix |
|---|---|---|
| `Invalid SIWE domain` (400) | Frontend URL host/port differs from `SIWE_DOMAIN` | Access frontend at `http://localhost:5173` (matching `SIWE_DOMAIN=localhost:5173` in `Backend/.env`). |
| `Nonce expired` or `already used` (401) | Reused signature or >5 min delay | Click **Connect MetaMask** again to fetch a fresh nonce. |
| `MetaMask Nonce too high` on Anvil restart | Anvil restarted and reset chain state | MetaMask → Settings → Advanced → **Clear activity tab data**. |
| `RecipientMissingRole` revert on `transferCustody` | Recipient wallet has no on-chain role | Grant `DISTRIBUTOR_ROLE` / `RETAILER_ROLE` / `CUSTOMER_ROLE` to the recipient via Admin or deploy script. |
| `Trained model ... not found` (503) | AI models not trained yet | Run `python train.py` inside `SupplyChain/AI-assist/`. |
| `CSRF verification failed` on refresh | Missing CSRF cookie or origin mismatch | Ensure `CSRF_TRUSTED_ORIGINS` includes `http://localhost:5173` and `ensureCsrfCookie()` ran. |

---

## 7. Security Checklist

- [x] **No secrets in code**: All keys, DB passwords, and RPC URLs loaded from `.env` (`.env.example` provided).
- [x] **Passwordless EIP-4361 SIWE**: Cryptographic signature verification + domain binding + 5-minute nonce TTL + atomic `select_for_update()` replay protection.
- [x] **JWT Hygiene**: Short-lived access token (15 min) stored in React memory only; rotated & blacklisted refresh token (7 days) in `httpOnly` cookie.
- [x] **CORS & CSRF**: Strict `CORS_ALLOWED_ORIGINS`, `CORS_ALLOW_CREDENTIALS=True`, `CSRF_TRUSTED_ORIGINS`, and `X-Frame-Options: DENY`.
- [x] **Rate Limiting**: DRF `AnonRateThrottle`, `UserRateThrottle`, and stricter `auth_siwe` (`15/min`) & `ai_inference` (`30/min`) throttles.
- [x] **Smart Contract Hardening**: OpenZeppelin `AccessControl`, `Pausable`, `ReentrancyGuard`, custom errors, strict forward state machine, and Foundry fuzz tests.
- [x] **Input Validation**: DRF serializers on all API inputs, TypeScript strict mode on frontend, and explicit bounds/zero-address checks in Solidity.
