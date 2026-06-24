"""Custom exceptions for the AI Object Namer addon."""


class AINamerError(Exception):
    """Base exception for AI Object Namer errors."""
    pass


class AIProviderError(AINamerError):
    """Base exception for AI provider errors."""
    pass


class APIKeyMissingError(AIProviderError):
    """API key is not configured."""
    pass


class APIRequestFailedError(AIProviderError):
    """API request failed."""
    pass


class InvalidResponseError(AIProviderError):
    """AI returned invalid/unparseable response."""
    pass


class OllamaNotRunningError(AIProviderError):
    """Ollama server is not running or not accessible."""
    pass


class ViewportCaptureError(AINamerError):
    """Error during viewport capture."""
    pass


class ObjectIsolationError(AINamerError):
    """Error during object isolation."""
    pass
