
import config

print("Number of networks:", config.NUM_NETWORKS)
print("Maximum nodes per network:", config.MAX_NODES_PER_NETWORK)

print("\nCCS Port:", config.CCS_PORT)

print("\nCAS Ports:")

for network, port in config.CAS_PORTS.items():
    print(f"Network {network}: Port {port}")

print("\nACK Timeout:", config.ACK_TIMEOUT)
print("Maximum Retries:", config.MAX_RETRIES)
print("Frame Error Probability:", config.ERROR_PROBABILITY)
print("ACK Drop Probability:", config.ACK_DROP_PROBABILITY)

print("\nConfiguration tests completed.")
