from datetime import datetime, timezone as dt_timezone
import logging

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from web3 import Web3

from apps.products.models import CustodyTransfer, Product, ProductStatus, StatusEvent
from .abi import SUPPLY_CHAIN_ABI
from .models import IndexerCheckpoint

logger = logging.getLogger(__name__)

STATUS_INT_MAP = {
    0: ProductStatus.MANUFACTURED,
    1: ProductStatus.SHIPPED,
    2: ProductStatus.IN_TRANSIT,
    3: ProductStatus.DELIVERED,
}


def _ts_to_dt(ts: int) -> datetime:
    return datetime.fromtimestamp(int(ts), tz=dt_timezone.utc)


class BlockchainIndexerService:
    """Indexes SupplyChainTracker contract events into PostgreSQL idempotently."""

    def __init__(self) -> None:
        self.rpc_url = settings.WEB3_RPC_URL
        self.contract_address = settings.CONTRACT_ADDRESS
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url, request_kwargs={"timeout": 5}))

    def _get_contract(self):
        if not self.contract_address:
            raise ValueError("CONTRACT_ADDRESS is not configured in .env")
        checksum_addr = Web3.to_checksum_address(self.contract_address)
        return self.w3.eth.contract(address=checksum_addr, abi=SUPPLY_CHAIN_ABI)

    def sync_events(self) -> dict:
        if not self.contract_address or not self.w3.is_connected():
            return {"synced": False, "reason": "RPC unreachable or CONTRACT_ADDRESS unset", "events": 0}

        contract = self._get_contract()
        checkpoint, _ = IndexerCheckpoint.objects.get_or_create(
            contract_address=self.contract_address.lower(),
            defaults={"chain_id": settings.CHAIN_ID, "last_indexed_block": 0},
        )

        latest_block = self.w3.eth.block_number
        from_block = checkpoint.last_indexed_block + 1 if checkpoint.last_indexed_block > 0 else 0
        if from_block > latest_block:
            return {"synced": True, "from_block": from_block, "to_block": latest_block, "events": 0}

        created_logs = contract.events.ProductCreated().get_logs(from_block=from_block, to_block=latest_block)
        status_logs = contract.events.StatusUpdated().get_logs(from_block=from_block, to_block=latest_block)
        transfer_logs = contract.events.CustodyTransferred().get_logs(from_block=from_block, to_block=latest_block)

        all_logs = sorted(
            [("created", e) for e in created_logs]
            + [("status", e) for e in status_logs]
            + [("transfer", e) for e in transfer_logs],
            key=lambda item: (item[1]["blockNumber"], item[1]["logIndex"]),
        )

        processed = 0
        with transaction.atomic():
            for kind, evt in all_logs:
                tx_hash = evt["transactionHash"].hex()
                if not tx_hash.startswith("0x"):
                    tx_hash = "0x" + tx_hash
                block_num = evt["blockNumber"]
                log_idx = evt["logIndex"]
                args = evt["args"]

                if kind == "created":
                    ts = _ts_to_dt(args["timestamp"])
                    Product.objects.update_or_create(
                        onchain_id=args["productId"],
                        defaults={
                            "sku": args["sku"],
                            "name": args["name"],
                            "batch_number": args["batchNumber"],
                            "manufacturer_address": args["manufacturer"].lower(),
                            "current_owner_address": args["manufacturer"].lower(),
                            "status": ProductStatus.MANUFACTURED,
                            "tx_hash": tx_hash,
                            "block_number": block_num,
                            "onchain_created_at": ts,
                            "onchain_updated_at": ts,
                        },
                    )
                    processed += 1

                elif kind == "status":
                    product = Product.objects.filter(onchain_id=args["productId"]).first()
                    if not product:
                        continue
                    old_st = STATUS_INT_MAP.get(args["oldStatus"], ProductStatus.MANUFACTURED)
                    new_st = STATUS_INT_MAP.get(args["newStatus"], ProductStatus.MANUFACTURED)
                    ts = _ts_to_dt(args["timestamp"])

                    # Score status transition for anomalies via AI-assist if available
                    is_anom, anom_score = self._score_status_anomaly(product, old_st, new_st, ts)

                    _, created = StatusEvent.objects.get_or_create(
                        tx_hash=tx_hash,
                        log_index=log_idx,
                        defaults={
                            "product": product,
                            "old_status": old_st,
                            "new_status": new_st,
                            "updated_by_address": args["updatedBy"].lower(),
                            "location": args["location"],
                            "note": args["note"],
                            "block_number": block_num,
                            "event_timestamp": ts,
                            "is_anomalous": is_anom,
                            "anomaly_score": anom_score,
                        },
                    )
                    if created:
                        product.status = new_st
                        product.current_location = args["location"]
                        if not product.origin_location:
                            product.origin_location = args["location"]
                        product.onchain_updated_at = ts
                        product.save(update_fields=["status", "current_location", "origin_location", "onchain_updated_at", "updated_at"])
                        processed += 1

                elif kind == "transfer":
                    product = Product.objects.filter(onchain_id=args["productId"]).first()
                    if not product:
                        continue
                    ts = _ts_to_dt(args["timestamp"])
                    _, created = CustodyTransfer.objects.get_or_create(
                        tx_hash=tx_hash,
                        log_index=log_idx,
                        defaults={
                            "product": product,
                            "from_address": args["from"].lower(),
                            "to_address": args["to"].lower(),
                            "location": args["location"],
                            "note": args["note"],
                            "block_number": block_num,
                            "event_timestamp": ts,
                        },
                    )
                    if created:
                        product.current_owner_address = args["to"].lower()
                        product.current_location = args["location"]
                        product.onchain_updated_at = ts
                        product.save(update_fields=["current_owner_address", "current_location", "onchain_updated_at", "updated_at"])
                        processed += 1

            checkpoint.last_indexed_block = latest_block
            checkpoint.save(update_fields=["last_indexed_block", "updated_at"])

        if processed > 0:
            cache.delete("dashboard_stats_v1")

        return {
            "synced": True,
            "from_block": from_block,
            "to_block": latest_block,
            "events": processed,
        }

    def verify_onchain(self, onchain_id: int) -> dict:
        if not self.contract_address or not self.w3.is_connected():
            return {"is_authentic": False, "rpc_connected": False}
        try:
            contract = self._get_contract()
            is_auth, prod, status_count, owner_count = contract.functions.verifyAuthenticity(onchain_id).call()
            return {
                "rpc_connected": True,
                "is_authentic": bool(is_auth),
                "onchain_id": prod[0],
                "sku": prod[1],
                "name": prod[2],
                "batch_number": prod[3],
                "manufacturer": prod[4].lower(),
                "status": STATUS_INT_MAP.get(prod[6], "MANUFACTURED"),
                "current_owner": prod[7].lower(),
                "status_history_count": status_count,
                "ownership_history_count": owner_count,
            }
        except Exception as exc:
            logger.warning("On-chain verification failed for %s: %s", onchain_id, exc)
            return {"is_authentic": False, "rpc_connected": True, "error": str(exc)}

    def _score_status_anomaly(self, product: Product, old_status: str, new_status: str, ts: datetime) -> tuple[bool, float | None]:
        try:
            from apps.ai_bridge.services import AIBridgeService

            hours_since_update = max(0.0, (ts - product.onchain_updated_at).total_seconds() / 3600.0)
            result = AIBridgeService.detect_anomaly(
                {
                    "hours_since_last_update": hours_since_update,
                    "status_step_delta": 1,
                    "custody_hops": product.custody_transfers.count(),
                    "hour_of_day": ts.hour,
                },
                log_to_db=False,
            )
            return bool(result.get("is_anomaly", False)), float(result.get("anomaly_score", 0.0))
        except Exception:
            return False, None
