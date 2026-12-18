from django.db import models


class ProductStatus(models.TextChoices):
    MANUFACTURED = "MANUFACTURED", "Manufactured"
    SHIPPED = "SHIPPED", "Shipped"
    IN_TRANSIT = "IN_TRANSIT", "In Transit"
    DELIVERED = "DELIVERED", "Delivered"


class Product(models.Model):
    onchain_id = models.BigIntegerField(unique=True, db_index=True)
    sku = models.CharField(max_length=64, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    batch_number = models.CharField(max_length=100)
    manufacturer_address = models.CharField(max_length=42, db_index=True)
    current_owner_address = models.CharField(max_length=42, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=ProductStatus.choices,
        default=ProductStatus.MANUFACTURED,
        db_index=True,
    )
    origin_location = models.CharField(max_length=200, blank=True, default="")
    current_location = models.CharField(max_length=200, blank=True, default="")
    metadata_uri = models.TextField(blank=True, default="")
    tx_hash = models.CharField(max_length=66)
    block_number = models.BigIntegerField(default=0)
    onchain_created_at = models.DateTimeField()
    onchain_updated_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products_product"
        ordering = ["-onchain_updated_at"]

    def __str__(self) -> str:
        return f"{self.sku} (#{self.onchain_id})"


class StatusEvent(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="status_events")
    old_status = models.CharField(max_length=20, choices=ProductStatus.choices)
    new_status = models.CharField(max_length=20, choices=ProductStatus.choices)
    updated_by_address = models.CharField(max_length=42, db_index=True)
    location = models.CharField(max_length=200)
    note = models.TextField(blank=True, default="")
    tx_hash = models.CharField(max_length=66)
    block_number = models.BigIntegerField()
    log_index = models.IntegerField()
    event_timestamp = models.DateTimeField()
    is_anomalous = models.BooleanField(default=False, db_index=True)
    anomaly_score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "products_status_event"
        ordering = ["event_timestamp", "log_index"]
        constraints = [
            models.UniqueConstraint(fields=["tx_hash", "log_index"], name="uq_status_event_tx_log"),
        ]
        indexes = [
            models.Index(fields=["product", "event_timestamp"], name="idx_status_prod_ts"),
        ]


class CustodyTransfer(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="custody_transfers")
    from_address = models.CharField(max_length=42, db_index=True)
    to_address = models.CharField(max_length=42, db_index=True)
    location = models.CharField(max_length=200)
    note = models.TextField(blank=True, default="")
    tx_hash = models.CharField(max_length=66)
    block_number = models.BigIntegerField()
    log_index = models.IntegerField()
    event_timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "products_custody_transfer"
        ordering = ["event_timestamp", "log_index"]
        constraints = [
            models.UniqueConstraint(fields=["tx_hash", "log_index"], name="uq_custody_tx_log"),
        ]
        indexes = [
            models.Index(fields=["product", "event_timestamp"], name="idx_custody_prod_ts"),
        ]
