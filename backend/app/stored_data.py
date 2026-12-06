"""Controlled diagnostics for stored records without including evidence values."""


class StoredDataError(RuntimeError):
    def __init__(self, record_id: str, field: str):
        self.record_id = record_id
        self.field = field
        super().__init__(f"Stored case {record_id!r} has invalid field {field}.")
