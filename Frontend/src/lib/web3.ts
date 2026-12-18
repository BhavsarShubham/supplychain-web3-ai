import { BrowserProvider, Contract, getAddress } from "ethers";

export const CONTRACT_ADDRESS =
  import.meta.env.VITE_CONTRACT_ADDRESS || "0x5FbDB2315678afecb367f032d93F642f64180aa3";
export const TARGET_CHAIN_ID = Number(import.meta.env.VITE_CHAIN_ID || 31337);

export const SUPPLY_CHAIN_ABI = [
  "function createProduct(string sku, string name, string batchNumber, string location, string metadataURI) returns (uint256)",
  "function transferCustody(uint256 productId, address to, string location, string note)",
  "function updateStatus(uint256 productId, uint8 newStatus, string location, string note)",
  "function verifyAuthenticity(uint256 productId) view returns (bool isAuthentic, tuple(uint256 id, string sku, string name, string batchNumber, address manufacturer, uint64 createdAt, uint8 status, address currentOwner, uint64 updatedAt, bool exists, string metadataURI) product, uint256 statusHistoryCount, uint256 ownershipHistoryCount)",
  "function totalProducts() view returns (uint256)",
];

declare global {
  interface Window {
    ethereum?: {
      request: (args: { method: string; params?: unknown[] }) => Promise<unknown>;
    };
  }
}

export async function getProviderAndSigner() {
  if (!window.ethereum) {
    throw new Error("MetaMask is not installed. Please install MetaMask to continue.");
  }
  const provider = new BrowserProvider(window.ethereum);
  await provider.send("eth_requestAccounts", []);

  const network = await provider.getNetwork();
  if (Number(network.chainId) !== TARGET_CHAIN_ID) {
    try {
      await window.ethereum.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: `0x${TARGET_CHAIN_ID.toString(16)}` }],
      });
    } catch {
      throw new Error(`Please switch MetaMask to chain ID ${TARGET_CHAIN_ID} (Local Anvil).`);
    }
  }

  const signer = await provider.getSigner();
  return { provider, signer };
}

export async function getSupplyChainContract() {
  const { signer } = await getProviderAndSigner();
  return new Contract(CONTRACT_ADDRESS, SUPPLY_CHAIN_ABI, signer);
}

/**
 * Builds a strict EIP-4361 Sign-In with Ethereum message.
 */
export function buildSiweMessage(params: {
  domain: string;
  address: string;
  uri: string;
  chainId: number;
  nonce: string;
  statement?: string;
}): string {
  const checksumAddress = getAddress(params.address);
  const issuedAt = new Date().toISOString();
  const statement = params.statement || "Sign in to SupplyTrack Web3 Supply Chain Platform.";

  return [
    `${params.domain} wants you to sign in with your Ethereum account:`,
    checksumAddress,
    "",
    statement,
    "",
    `URI: ${params.uri}`,
    `Version: 1`,
    `Chain ID: ${params.chainId}`,
    `Nonce: ${params.nonce}`,
    `Issued At: ${issuedAt}`,
  ].join("\n");
}
