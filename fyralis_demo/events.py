"""fyralis_demo/events.py — domain-event subscribers for the demo overlay.

Registered into core's process-local event bus via the
``company_os.event_subscribers`` entry-point group (see lib.shared.events).
``register`` is called once per process with core's ``subscribe`` function.

Today the only subscription fans ``recommendation.event`` out to the demo SSE
action-list streams. The bus payload (tenant_id, actor_id, event,
recommendation_id, summary) matches ``publish_recommendation_event`` exactly, so
it is wired as the handler directly.
"""
from __future__ import annotations

from collections.abc import Callable


def register(subscribe: Callable[..., None]) -> None:
    from fyralis_demo.sse import publish_recommendation_event

    subscribe("recommendation.event", publish_recommendation_event)
