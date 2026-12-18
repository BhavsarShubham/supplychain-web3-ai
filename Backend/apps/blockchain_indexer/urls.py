from django.urls import path
from .views import IndexerStatusView, IndexerSyncView

urlpatterns = [
    path("sync/", IndexerSyncView.as_view(), name="indexer-sync"),
    path("status/", IndexerStatusView.as_view(), name="indexer-status"),
]
