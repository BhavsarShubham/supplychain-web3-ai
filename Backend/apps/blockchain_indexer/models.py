from django.db import models


class IndexerCheckpoint(models.Model):
    contract_address = models.CharField(max_length=42, unique=True)
    chain_id = models.BigIntegerField(default=31337)
    last_indexed_block = models.BigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "indexer_checkpoint"

    def __str__(self) -> str:
        return f"{self.contract_address} @ block {self.last_indexed_block}"
