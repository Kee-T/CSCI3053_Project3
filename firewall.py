
"""
firewall.py
Reads and applies firewall rules for Project #3.
"""

class Firewall:

    def __init__(self, filename="firewall.txt"):
        self.filename = filename
        self.rules = []

        self.load_rules()

    def load_rules(self):
        """Read firewall rules from the configuration file."""

        self.rules = []

        try:
            with open(self.filename, "r") as file:

                for line in file:
                    line = line.strip()

                    # Ignore blank lines.
                    if not line:
                        continue

                    # Split address and rule.
                    parts = line.split(":")

                    if len(parts) != 2:
                        continue

                    address = parts[0].strip()
                    permission = parts[1].strip().lower()

                    if permission != "local":
                        continue

                    network, node = address.split("_")

                    network = int(network)

                    if node == "#":
                        node = None
                    else:
                        node = int(node)

                    self.rules.append((network, node))

            print("Firewall rules loaded:")
            for network, node in self.rules:
                if node is None:
                    print(f"Network {network}: local traffic only")
                else:
                    print(f"Node {network}_{node}: local traffic only")

        except FileNotFoundError:
            print("Firewall file not found:", self.filename)

    def is_global_allowed(self, destination_network, destination_node):
        """
        Check whether global traffic can reach a destination.

        Returns False if the destination matches a local-only rule.
        """

        for network, node in self.rules:

            # Check whether the rule matches the destination.
            if network == destination_network:

                # Wildcard: all nodes in this network.
                if node is None:
                    return False

                # Specific node.
                if node == destination_node:
                    return False

        return True

    def is_local_allowed(self, source_network, destination_network):
        """
        Local traffic is allowed within the same star.
        """

        return source_network == destination_network

    def check_traffic(
        self,
        source_network,
        destination_network,
        destination_node
    ):
        """Determine whether a frame should be forwarded."""

        # Local traffic.
        if source_network == destination_network:
            return self.is_local_allowed(
                source_network,
                destination_network
            )

        # Global traffic.
        return self.is_global_allowed(
            destination_network,
            destination_node
        )
