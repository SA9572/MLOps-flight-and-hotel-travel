class ExternalServiceError(Exception):
    """Raised when an external API call fails after retries/fallback."""


class ModelNotTrainedError(Exception):
    """Raised when a recommendation is requested before training artifacts exist."""
