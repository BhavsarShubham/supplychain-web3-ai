from rest_framework import serializers
from .models import CustodyTransfer, Product, StatusEvent


class StatusEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = StatusEvent
        fields = [
            "id",
            "old_status",
            "new_status",
            "updated_by_address",
            "location",
            "note",
            "tx_hash",
            "block_number",
            "log_index",
            "event_timestamp",
            "is_anomalous",
            "anomaly_score",
        ]


class CustodyTransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustodyTransfer
        fields = [
            "id",
            "from_address",
            "to_address",
            "location",
            "note",
            "tx_hash",
            "block_number",
            "log_index",
            "event_timestamp",
        ]


class ProductListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "onchain_id",
            "sku",
            "name",
            "batch_number",
            "manufacturer_address",
            "current_owner_address",
            "status",
            "origin_location",
            "current_location",
            "tx_hash",
            "onchain_created_at",
            "onchain_updated_at",
        ]


class ProductDetailSerializer(serializers.ModelSerializer):
    status_events = StatusEventSerializer(many=True, read_only=True)
    custody_transfers = CustodyTransferSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "onchain_id",
            "sku",
            "name",
            "batch_number",
            "manufacturer_address",
            "current_owner_address",
            "status",
            "origin_location",
            "current_location",
            "metadata_uri",
            "tx_hash",
            "block_number",
            "onchain_created_at",
            "onchain_updated_at",
            "status_events",
            "custody_transfers",
        ]
