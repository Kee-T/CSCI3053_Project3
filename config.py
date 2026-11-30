
"""
config.py
Configuration settings for Project #3.
"""

# Number of networks (star networks).
NUM_NETWORKS = 3

# Number of nodes allowed in each network.
MAX_NODES_PER_NETWORK = 16

# Host used for local TCP communication.
HOST = "127.0.0.1"

# Port assignments.
CCS_PORT = 5000

# Each CAS gets its own port.
CAS_PORTS = {
    1: 5001,
    2: 5002,
    3: 5003
}

# Timeout settings.
ACK_TIMEOUT = 2.0

# Maximum number of transmission attempts.
MAX_RETRIES = 5

# Probability of creating a corrupted frame.
ERROR_PROBABILITY = 0.05

# Probability of dropping an ACK.
ACK_DROP_PROBABILITY = 0.05

# Shadow CCS backup port
SHADOW_CCS_PORT = 5004