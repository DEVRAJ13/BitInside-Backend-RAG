import uuid
from sqlalchemy.types import TypeDecorator, BINARY

def uuid_to_bin(u: uuid.UUID) -> bytes:
    b = u.bytes
    return b[6:8] + b[4:6] + b[0:4] + b[8:]      # same as UUID_TO_BIN(x, 1)

def bin_to_uuid(b: bytes) -> uuid.UUID:
    return uuid.UUID(bytes=b[4:8] + b[2:4] + b[0:2] + b[8:])   # same as BIN_TO_UUID(x, 1)

class UUIDBin(TypeDecorator):
    """Python UUID  <->  MySQL BINARY(16) with swapped time bits."""
    impl = BINARY(16)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, str):
            value = uuid.UUID(value)
        return uuid_to_bin(value)

    def process_result_value(self, value, dialect):
        return bin_to_uuid(value) if value is not None else None