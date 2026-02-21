"""Custom exceptions for deed validation (Gate 2)."""


class DeedValidationError(Exception):
    """Base for all deed validation errors."""

    pass


class DateRecordedBeforeSignedError(DeedValidationError):
    """Raised when date_recorded is before date_signed."""

    def __init__(self, date_signed: str, date_recorded: str):
        self.date_signed = date_signed
        self.date_recorded = date_recorded
        super().__init__(
            f"Date recorded ({date_recorded}) is before date signed ({date_signed}). "
            "A document cannot be recorded before it was signed."
        )


class AmountMismatchError(DeedValidationError):
    """Raised when numeric amount and words amount differ."""

    def __init__(self, amount_numeric: float | int, amount_from_words: float | int):
        self.amount_numeric = amount_numeric
        self.amount_from_words = amount_from_words
        super().__init__(
            f"Amount mismatch: numeric={amount_numeric}, from words={amount_from_words}. "
            "Do not silently pick one; flag for review."
        )


class CountyNotFoundError(DeedValidationError):
    """Raised when extracted county string cannot be matched to counties.json."""

    def __init__(self, extracted_name: str):
        self.extracted_name = extracted_name
        super().__init__(f"County not found: {extracted_name}. Cannot resolve tax rate.")
