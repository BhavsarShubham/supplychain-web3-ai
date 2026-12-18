import time
from django.core.management.base import BaseCommand
from apps.blockchain_indexer.services import BlockchainIndexerService


class Command(BaseCommand):
    help = "Index SupplyChainTracker smart contract events into PostgreSQL."

    def add_arguments(self, parser):
        parser.add_argument("--watch", action="store_true", help="Continuously poll for new blocks.")
        parser.add_argument("--interval", type=int, default=3, help="Polling interval in seconds.")

    def handle(self, *args, **options):
        service = BlockchainIndexerService()
        if not options["watch"]:
            res = service.sync_events()
            self.stdout.write(self.style.SUCCESS(f"Sync complete: {res}"))
            return

        self.stdout.write(self.style.SUCCESS("Starting blockchain event watcher..."))
        while True:
            res = service.sync_events()
            if res.get("events", 0) > 0:
                self.stdout.write(self.style.SUCCESS(f"Indexed events: {res}"))
            time.sleep(options["interval"])
