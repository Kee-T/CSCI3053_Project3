
from frame import Frame

# Create a regular data frame.
frame = Frame(
    dst=2,
    src=1,
    data="HELLO"
)

# Convert frame to binary.
binary_frame = frame.to_bytes()

print("Original frame:")
print(frame)

print("\nBinary frame:")
print(binary_frame)

# Reconstruct the frame.
received_frame = Frame.from_bytes(binary_frame)

print("\nReconstructed frame:")
print(received_frame)

# Create a positive ACK.
ack = Frame(
    dst=1,
    src=2,
    ack_type=Frame.POSITIVE_ACK
)

print("\nACK frame:")
print(ack)

# Convert and reconstruct ACK.
ack_binary = ack.to_bytes()
received_ack = Frame.from_bytes(ack_binary)

print("\nReconstructed ACK:")
print(received_ack)

# Test CRC error detection.
bad_frame = bytearray(binary_frame)
bad_frame[-1] ^= 1

try:
    Frame.from_bytes(bad_frame)
    print("ERROR: CRC test failed")
except ValueError:
    print("\nCRC error successfully detected!")

print("\nAll frame tests completed.")
