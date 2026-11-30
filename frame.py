
"""
frame.py
Defines the binary frame format used by Project #3.
"""

class Frame:
    HEADER_SIZE = 4

    NO_RESPONSE = 0
    CRC_ERROR = 1
    FIREWALLED = 2
    POSITIVE_ACK = 3

    def __init__(self, dst, src, data=b"", ack_type=None):
        if not 1 <= dst <= 255:
            raise ValueError("Destination must be between 1 and 255")

        if not 1 <= src <= 255:
            raise ValueError("Source must be between 1 and 255")

        if isinstance(data, str):
            data = data.encode("utf-8")

        if len(data) > 255:
            raise ValueError("Frame data cannot exceed 255 bytes")

        if ack_type is None and len(data) == 0:
            raise ValueError("Data frames must contain at least one byte")

        if ack_type is not None and ack_type not in range(4):
            raise ValueError("Invalid ACK type")

        self.dst = dst
        self.src = src
        self.data = data
        self.ack_type = ack_type

    @staticmethod
    def calculate_crc(raw):
        """
        Calculate the checksum by adding all frame bytes.
        The CRC field must be zero during calculation.
        """
        return sum(raw) % 256

    def to_bytes(self):
        """
        Convert the frame into the required binary format.
        """

        if self.ack_type is None:
            size = len(self.data)

            raw = bytearray([
                self.dst,
                self.src,
                0,
                size
            ])

            raw.extend(self.data)

        else:
            raw = bytearray([
                self.dst,
                self.src,
                0,
                0,
                self.ack_type
            ])

        raw[2] = self.calculate_crc(raw)

        return bytes(raw)

    @classmethod
    def from_bytes(cls, raw):
        """
        Reconstruct a Frame from received binary data.
        """

        if len(raw) < 4:
            raise ValueError("Frame is too short")

        raw = bytearray(raw)

        dst = raw[0]
        src = raw[1]
        received_crc = raw[2]
        size = raw[3]

        # Save the original CRC and zero it for verification.
        raw[2] = 0

        calculated_crc = cls.calculate_crc(raw)

        if calculated_crc != received_crc:
            raise ValueError("CRC error detected")

        if size == 0:
            if len(raw) != 5:
                raise ValueError("Invalid ACK frame length")

            ack_type = raw[4]

            if ack_type not in range(4):
                raise ValueError("Invalid ACK type")

            return cls(
                dst=dst,
                src=src,
                ack_type=ack_type
            )

        if len(raw) != 4 + size:
            raise ValueError("Invalid data frame length")

        return cls(
            dst=dst,
            src=src,
            data=bytes(raw[4:])
        )

    def is_ack(self):
        return self.ack_type is not None

    def __str__(self):
        if self.is_ack():
            return (
                f"ACK(src={self.src}, dst={self.dst}, "
                f"type={self.ack_type})"
            )

        return (
            f"DATA(src={self.src}, dst={self.dst}, "
            f"data={self.data!r})"
        )
