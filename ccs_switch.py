
# ccs_switch.py
# Central Core Switch for the Star of Stars Network

import socket
import threading
from frame import Frame
from firewall import Firewall
import config
import queue


class CCSSwitch:

    def __init__(self):
        self.host = config.HOST
        self.port = config.CCS_PORT

        self.firewall = Firewall()

        # Load the firewall table for distribution to CAS switches.
        with open("firewall.txt", "rb") as file:
                self.firewall_table = file.read()
        # Store network-wide firewall restrictions.
        self.restricted_networks = set()

        for line in self.firewall_table.decode("utf-8").splitlines():

            address, separator, permission = line.partition(":")

            if not separator:
                continue

            network, underscore, node = address.strip().partition("_")

            # Only process network-wide local restrictions.
            if (
                underscore
                and node.strip() == "#"
                and permission.strip().lower() == "local"
                and network.strip().isdigit()
            ):

                self.restricted_networks.add(int(network))

        # Global Forwarding Table (GFT)
        self.gft = {}
        # Preloaded mapping of node addresses to their networks.
        self.node_to_network = {
        (network - 1) * 16 + number: network
        for network in range(1, config.NUM_NETWORKS + 1)
        for number in range(
                1, config.MAX_NODES_PER_NETWORK + 1
        )
        }

        # Learned forwarding connections for CAS switches.
        self.learned_networks = {}

        self.server_socket = None
        self.running = True

        # FIFO queue for incoming global frames.
        self.frame_queue = queue.Queue()

        # Notify the network runner when the switch is listening.
        self.listening_event = threading.Event()

        self.lock = threading.Lock()
        self.send_lock = threading.Lock()

    # Look up the network associated with a node address.
    def get_network(self, address):

        return self.node_to_network.get(address, 0)

    # Determine the node number
    def get_node(self, address):
        return ((address - 1) % 16) + 1

    # Receive an exact number of bytes
    def receive_exact(self, connection, size):
        data = b""

        while len(data) < size:
            chunk = connection.recv(size - len(data))

            if not chunk:
                return None

            data += chunk

        return data

    # Receive a complete frame
    def receive_frame(self, connection):
        header = self.receive_exact(connection, 4)

        if header is None:
            return None

        size = header[3]

        # ACK frames have one additional byte
        if size == 0:
            body = self.receive_exact(connection, 1)
        else:
            body = self.receive_exact(connection, size)

        if body is None:
            return None

        return header + body


    # Forward a frame to the appropriate CAS.
    def forward_frame(self, network, raw):

        source_network = self.get_network(raw[1])

        with self.lock:

            connection = self.gft.get(network)
            learned = self.learned_networks.get(network)

            # Forward directly when the destination is learned.
            if connection is not None and learned is connection:

                targets = [(network, connection)]
                direct = True

            else:

                # Flood to other registered CAS switches.
                targets = [
                    (cas_network, cas_connection)
                    for cas_network, cas_connection
                    in self.gft.items()
                    if cas_network != source_network
                ]

                direct = False

        if direct:

            print(
                f"[CCS] Direct forwarding to CAS {network}"
            )

        else:

            print(
                f"[CCS] Unknown destination network {network}. "
                "Flooding frame."
            )

        delivered = False

        for cas_network, connection in targets:

            try:

                with self.send_lock:
                    connection.sendall(raw)

                # Only count delivery to the intended CAS.
                if cas_network == network:
                    delivered = True

            except OSError:

                print(
                    f"[CCS] Failed to reach CAS {cas_network}"
                )

        return delivered


    # Return AC=00 when the destination CAS is unavailable.
    def send_no_response(self, source, destination):

        source_network = self.get_network(source)

        nack = Frame(
            dst=source,
            src=destination,
            ack_type=Frame.NO_RESPONSE
        )

        self.forward_frame(
            source_network,
            nack.to_bytes()
        )

        print(
            f"[CCS] AC=00 sent to CAS {source_network}"
        )


    # Send a firewall NACK to the source CAS
    def send_firewall_nack(self, source, destination):

        source_network = self.get_network(source)

        nack = Frame(
            dst=source,
            src=destination,
            ack_type=Frame.FIREWALLED
        )

        self.forward_frame(
            source_network,
            nack.to_bytes()
        )

        print(f"[CCS] Firewall NACK sent to CAS "
              f"{source_network}")


    # Process global frames in FIFO order.
    def process_queue(self):

        while self.running:

            try:

                raw = self.frame_queue.get(
                    timeout=0.5
                )

            except queue.Empty:
                continue

            try:

                # Apply firewall and forwarding decisions.
                self.process_frame(raw)

            except OSError as error:

                print(
                    f"[CCS] Frame processing error: {error}"
                )

            finally:

                self.frame_queue.task_done()


    # Process incoming frames
    def process_frame(self, raw):

        destination = raw[0]
        source = raw[1]

        source_network = self.get_network(source)
        destination_network = self.get_network(destination)
        # Reject addresses outside the configured network.
        if source_network == 0 or destination_network == 0:

            print("[CCS] Invalid network address")
            return

        source_node = self.get_node(source)
        destination_node = self.get_node(destination)

        # Forward ACK frames without modification
        if raw[3] == 0:

            print(f"[CCS] Forwarding ACK: "
                  f"{source_network}_{source_node} -> "
                  f"{destination_network}_{destination_node}")

            self.forward_frame(destination_network, raw)
            return

        print(f"[CCS] Global frame: "
              f"{source_network}_{source_node} -> "
              f"{destination_network}_{destination_node}")

        # CCS handles network-wide firewall restrictions.
        allowed = (
            destination_network not in self.restricted_networks
        )

        if not allowed:

            print(
                f"[CCS] Network {destination_network} "
                "blocked by global firewall"
            )

            self.send_firewall_nack(
                source,
                destination
            )

            return

        # Forward permitted traffic to destination CAS
        print(f"[CCS] Traffic allowed. "
              f"Forwarding to CAS {destination_network}")

        delivered = self.forward_frame(
            destination_network, raw
        )

        if not delivered:

            self.send_no_response(
                source,
                destination
            )

    
    # Distribute the firewall table to a CAS.
    def send_firewall_table(self, connection):

        size = len(self.firewall_table)

        header = size.to_bytes(4, byteorder="big")

        with self.send_lock:
            connection.sendall(
                header + self.firewall_table
            )


    # Process a forwarding table synchronization message.
    def synchronize_forwarding_table(
        self, network, connection, raw
    ):

        # Verify the internal control message format.
        expected = bytes([0, raw[1], 0, 0, 0])

        if raw != expected:
            return

        # Verify that the source belongs to this CAS.
        if self.get_network(raw[1]) != network:
            return

        with self.lock:

            # Make sure the connection is still registered.
            if self.gft.get(network) is not connection:
                return

            self.learned_networks[network] = connection

        print(
            f"[CCS:{self.port}] "
            f"Forwarding table synchronized for Network {network}"
        )


    # Handle a connection from a CAS.
    def handle_cas(self, connection):

        network = None

        try:

            # Receive CAS registration number.
            registration = self.receive_exact(connection, 1)

            if registration is None:
                return

            network = registration[0]

            print(f"[CCS] Registration received: {network}")

            if not 1 <= network <= config.NUM_NETWORKS:
                print("[CCS] Invalid network registration")
                return

            # Send firewall rules to the CAS.
            self.send_firewall_table(connection)

            print(f"[CCS] Firewall table sent to CAS {network}")

            # Register CAS in the Global Forwarding Table.
            with self.lock:
                self.gft[network] = connection

            print(f"[CCS] CAS {network} connected")

            while self.running:

                raw = self.receive_frame(connection)

                if raw is None:
                    break

                # Internal forwarding table update.
                if raw[0] == 0:

                    self.synchronize_forwarding_table(
                        network,
                        connection,
                        raw
                    )

                    continue

                if self.get_network(raw[1]) != network:
                    continue
                # Learn which connection belongs to this network.
                with self.lock:

                    if self.gft.get(network) is not connection:
                        continue

                    if self.learned_networks.get(network) is not connection:

                        self.learned_networks[network] = connection

                        print(
                            f"[CCS] Learned network {network}"
                        )

                self.frame_queue.put(raw)

        except Exception as error:

            print(f"[CCS] Connection error: {error}")

        finally:

            if network is not None:

                with self.lock:
                    if self.gft.get(network) is connection:
                        del self.gft[network]
                    if self.learned_networks.get(network) is connection:
                        del self.learned_networks[network]

                print(f"[CCS] CAS {network} disconnected")

            connection.close()


    # Start the CCS server
    def run(self):

        self.server_socket = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM
        )

        self.server_socket.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        self.server_socket.bind(
            (self.host, self.port)
        )

        self.server_socket.listen()
        # Periodically check whether the switch should stop.
        self.server_socket.settimeout(0.5)

        # Signal that the server is ready for connections.
        self.listening_event.set()

        print(f"[CCS] Listening on port {self.port}")
        # Start the frame queue processing thread.
        queue_worker = threading.Thread(
            target=self.process_queue,
            daemon=True
        )

        queue_worker.start()

        print(
            f"[CCS] Frame queue worker started "
            f"on port {self.port}"
        )

        while self.running:

            try:

                connection, address = self.server_socket.accept()

            except socket.timeout:
                continue

            except OSError:

                if not self.running:
                    break

                raise

            thread = threading.Thread(
                target=self.handle_cas,
                args=(connection,),
                daemon=True
            )

            thread.start()
