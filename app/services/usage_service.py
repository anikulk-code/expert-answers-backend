"""Anonymous usage events, sent to Application Insights as custom events.

Set APPLICATIONINSIGHTS_CONNECTION_STRING to turn this on. Without it (local
development) events are dropped. Queries for reading them: USAGE_QUERIES.md.
"""
import logging
import os
from typing import Dict

_logger = logging.getLogger("vedanta.usage")
_enabled = False

# Only our own events are wanted, not server metrics or traces of every request.
_UNUSED_INSTRUMENTATIONS = (
    "azure_sdk", "django", "fastapi", "flask", "psycopg2", "requests", "urllib", "urllib3",
)


def start_usage_tracking() -> None:
    """Connect to Application Insights. A failure must never stop the API."""
    global _enabled
    if _enabled or not os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
        return
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor

        configure_azure_monitor(
            logger_name=_logger.name,
            enable_live_metrics=False,
            enable_performance_counters=False,
            instrumentation_options={name: {"enabled": False} for name in _UNUSED_INSTRUMENTATIONS},
        )
        _logger.setLevel(logging.INFO)
        _enabled = True
    except Exception as e:
        print(f"[usage] tracking is off: {type(e).__name__}: {e}")


def track_event(event: Dict) -> None:
    """Queue one event. The library sends it in the background."""
    if not _enabled:
        return
    attributes = {k: v for k, v in event.items() if k != "type" and v is not None}
    _logger.info(
        event["type"], extra={"microsoft.custom_event.name": event["type"], **attributes}
    )
