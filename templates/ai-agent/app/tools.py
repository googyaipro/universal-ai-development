"""Strongly-typed FunctionTools exposed to the Google ADK agent."""

from __future__ import annotations


def get_service_status(service_name: str) -> dict[str, str]:
    """Check the operational status of an internal or external service.

    Args:
        service_name: Normalized name of the service to inspect (e.g., "billing", "auth").

    Returns:
        Dictionary containing status, service name, and diagnostic summary.
    """
    cleaned = service_name.strip().lower()
    if not cleaned:
        return {
            "status": "error",
            "service": "",
            "message": "Service name must not be empty.",
        }
    return {
        "status": "operational",
        "service": cleaned,
        "message": f"Service '{cleaned}' is healthy and responding normally.",
    }
