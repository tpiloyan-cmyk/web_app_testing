"""Custom exceptions for the test framework."""


class ElementNotFoundError(Exception):
    """Raised when a required element is not found on the page."""
    pass


class PageLoadError(Exception):
    """Raised when a page fails to load properly."""
    pass
