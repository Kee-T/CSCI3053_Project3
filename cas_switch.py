
# cas_switch.py
# Core Arm-end Switch for the Star of Stars Network

import socket
import threading
from frame import Frame
from firewall import Firewall
import config
import queue


class CASSwitch:

    def __init__(self, network):
        self.network = network
        self.host = config.HOST
        self.port = config.CAS_PORTS[network]

        # Firewall rules will be recieved from the CCS.
        self.firewall = None

        # Local forwarding table
        self.nodes = {}
        # Preloaded addresses belonging to this local network.
        self.local_addresses = {
                (self.network - 1) * 16 + number
                for number in range(
                        1, config.MAX_NODES_PER_NETWORK + 1
                )
        }

        # Forwarding table learned from incoming frames.
        self.learned_nodes = {}

        # Connections to the primary and shadow CCS.
        self.ccs_links = {}
        self.ccs_lock = threading.Lock()
        self.server_socket = None
        self.running = True
        # FIFO queue for incoming frames.
        self.frame_queue = queue.Queue()
        self.lock = threading.Lock()
        self.send_lock = threading.Lock()

    # Determine the network of a node address
    def get_network(self, address):
        return ((address - 1) // 16) + 1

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

        # ACK frames contain one additional byte
        if size == 0:
            body = self.receive_exact(connection, 1)
        else:
            body = self.receive_exact(connection, size)

        if body is None:
            return None

        return header + body

    # Send a frame through a socket
    def send_frame(self, connection, raw):
        with self.send_lock:
            connection.sendall(raw)

    
    # Forward a frame to a local destination.
    def forward_local(self, address, raw):

        # Ignore flooded frames intended for another network.
        if address not in self.local_addresses:

            print(
                f"[CAS {self.network}] "
                "Ignoring frame for another network"
            )

            return False

        with self.lock:

            connection = self.nodes.get(address)
            learned = self.learned_nodes.get(address)

            # Use direct forwarding if the address is learned.
            if connection is not None and learned is connection:

                targets = [(address, connection)]
                direct = True

            else:

                # Flood to connected nodes except the source.
                targets = [
                    (node_address, node_connection)
                    for node_address, node_connection
                    in self.nodes.items()
                    if node_address != raw[1]
                ]

                direct = False

        if direct:

            print(
                f"[CAS {self.network}] "
                f"Direct forwarding to address {address}"
            )

        else:

            print(
                f"[CAS {self.network}] "
                f"Unknown destination {address}. Flooding frame."
            )

        delivered = False

        for node_address, connection in targets:

            try:

                self.send_frame(connection, raw)

                # Only count delivery to the intended destination.
                if node_address == address:
                    delivered = True

            except OSError:

                print(
                    f"[CAS {self.network}] "
                    f"Unable to reach node {node_address}"
                )

        return delivered

    
    # Receive firewall rules from a central switch.
    def receive_firewall_table(self, connection):

        header = self.receive_exact(connection, 4)

        if header is None:
            raise ConnectionError(
                "Unable to receive firewall table size"
            )

        size = int.from_bytes(header, byteorder="big")

        table = self.receive_exact(connection, size)

        if table is None:
            raise ConnectionError(
                "Unable to receive firewall table"
            )

        return table

    
    
    # Connect to both primary and shadow CCS switches.
    def connect_ccs(self):

        switches = [
            ("primary", config.CCS_PORT),
            ("shadow", config.SHADOW_CCS_PORT)
        ]

        firewall_table = None

        for name, port in switches:

            connection = None

            try:

                connection = socket.create_connection(
                    (config.HOST, port),
                    timeout=3
                )

                # Register this CAS with the central switch.
                connection.sendall(bytes([self.network]))

                # Receive the firewall table.
                table = self.receive_firewall_table(
                    connection
                )

                # Verify that both switches use the same rules.
                if firewall_table is None:

                    firewall_table = table

                elif table != firewall_table:

                    print(
                        f"[CAS {self.network}] "
                        "Firewall synchronization mismatch"
                    )

                    connection.close()
                    continue

                connection.settimeout(None)

                with self.ccs_lock:
                    self.ccs_links[name] = connection

                print(
                    f"[CAS {self.network}] "
                    f"Connected to {name} CCS"
                )

            except OSError as error:

                print(
                    f"[CAS {self.network}] "
                    f"{name} CCS unavailable: {error}"
                )

                if connection is not None:
                    connection.close()

        # At least one central switch must be available.
        if not self.ccs_links:

            raise ConnectionError(
                "No central switches available"
            )

        # Save the synchronized firewall table.
        filename = f"cas{self.network}_firewall.txt"

        with open(filename, "wb") as file:
            file.write(firewall_table)

        self.firewall = Firewall(filename)

        if len(self.ccs_links) == 2:

            print(
                f"[CAS {self.network}] "
                "Primary and shadow firewall tables synchronized"
            )

        # Receive frames from both central switches.
        for name, connection in self.ccs_links.copy().items():

            thread = threading.Thread(
                target=self.receive_from_ccs,
                args=(name, connection),
                daemon=True
            )

            thread.start()

        with self.ccs_lock:

            active = (
                "primary"
                if "primary" in self.ccs_links
                else "shadow"
            )

        print(
            f"[CAS {self.network}] "
            f"Active CCS: {active}"
        )

    
    # Remove a failed central switch connection.
    def drop_ccs_link(self, name, connection):

        with self.ccs_lock:

            if self.ccs_links.get(name) is not connection:
                return

            del self.ccs_links[name]

            shadow_available = "shadow" in self.ccs_links

        try:
            connection.shutdown(socket.SHUT_RDWR)

        except OSError:
            pass

        connection.close()

        print(
            f"[CAS {self.network}] "
            f"{name} CCS disconnected"
        )

        # Automatically switch to the backup.
        if name == "primary" and shadow_available and self.running:

            print(
                f"[CAS {self.network}] "
                "FAILOVER: Switched to Shadow CCS"
            )


    # Update the Shadow CCS with the source address
    # learned from outgoing global traffic.
    def synchronize_shadow(self, raw):

        with self.ccs_lock:

            primary = self.ccs_links.get("primary")
            shadow = self.ccs_links.get("shadow")

        # Synchronization is only needed when both
        # central switches are connected.
        if primary is None or shadow is None:
            return

        source = raw[1]

        # Internal control message:
        # DST=0, SRC=source, CRC=0, SIZE=0, CONTROL=0
        update = bytes([0, source, 0, 0, 0])

        try:

            self.send_frame(shadow, update)

            print(
                f"[CAS {self.network}] "
                "Forwarding table update sent to Shadow CCS"
            )

        except OSError:

            self.drop_ccs_link("shadow", shadow)

    # Forward global frames through an available CCS.
    def forward_global(self, raw):

        # Keep the backup forwarding table updated.
        self.synchronize_shadow(raw)

        # Prefer the primary CCS, then use the shadow.
        for name in ("primary", "shadow"):

            with self.ccs_lock:

                connection = self.ccs_links.get(name)

            if connection is None:
                continue

            try:

                self.send_frame(connection, raw)

                return True

            except OSError:

                self.drop_ccs_link(name, connection)

        print(
            f"[CAS {self.network}] "
            "ERROR: No CCS connection available"
        )

        return False



    # Send an AC=00 response when a destination is unavailable.
    def send_no_response(self, source, destination):

        nack = Frame(
            dst=source,
            src=destination,
            ack_type=Frame.NO_RESPONSE
        )

        raw = nack.to_bytes()

        print(
            f"[CAS {self.network}] "
            f"Sending AC=00 to address {source}"
        )

        # Return the acknowledgment to the source network.
        if source in self.local_addresses:

            self.forward_local(source, raw)

        else:

            self.forward_global(raw)



    # Send a firewall NACK back to the source node.
    def send_firewall_nack(self, source, destination):

        nack = Frame(
            dst=source,
            src=destination,
            ack_type=Frame.FIREWALLED
        )

        raw = nack.to_bytes()

        print(
            f"[CAS {self.network}] "
            f"Sending firewall NACK to address {source}"
        )

        # Return the NACK directly if the source is local.
        if source in self.local_addresses:

            self.forward_local(source, raw)

        # Otherwise, return the NACK through the CCS.
        else:

            self.forward_global(raw)


    # Process frames arriving from a central switch.
    def process_global_frame(self, raw):

        destination = raw[0]
        source = raw[1]

        # Ignore frames flooded to the wrong network.
        if destination not in self.local_addresses:

            print(
                f"[CAS {self.network}] "
                "Ignoring frame for another network"
            )

            return

        # Forward acknowledgments without firewall filtering.
        if raw[3] == 0:

            self.forward_local(destination, raw)
            return

        destination_network = self.get_network(destination)
        destination_node = self.get_node(destination)

        # Check the destination against the received firewall table.
        allowed = self.firewall.is_global_allowed(
            destination_network,
            destination_node
        )

        if not allowed:

            print(
                f"[CAS {self.network}] "
                f"Node {destination_network}_{destination_node} "
                "blocked by local firewall"
            )

            self.send_firewall_nack(
                source,
                destination
            )

            return

        # Forward permitted DATA to the destination node.
        delivered = self.forward_local(
            destination,
            raw
        )

        # Return AC=00 if the destination is unavailable.
        if not delivered:

            self.send_no_response(
                source,
                destination
            )



    # Process incoming frames in FIFO order.
    def process_queue(self):

        while self.running:

            try:

                origin, raw = self.frame_queue.get(
                    timeout=0.5
                )

            except queue.Empty:
                continue

            try:

                # Frames received from local nodes.
                if origin == "node":

                    self.process_frame(raw)

                # Frames received from a central switch.
                elif origin == "ccs":

                    self.process_global_frame(raw)

            except OSError as error:

                print(
                    f"[CAS {self.network}] "
                    f"Frame processing error: {error}"
                )

            finally:

                self.frame_queue.task_done()


    # Process frames received from local nodes
    def process_frame(self, raw):

        destination = raw[0]
        source = raw[1]

        source_network = self.get_network(source)
        destination_network = self.get_network(destination)

        destination_node = self.get_node(destination)

        # ACK frames are forwarded without modification
        if raw[3] == 0:

            if destination in self.local_addresses:
                self.forward_local(destination, raw)
            else:
                self.forward_global(raw)

            return

        # Local traffic
        if destination in self.local_addresses:

            print(f"[CAS {self.network}] "
                  f"Local frame: {source} -> {destination}")

            allowed = self.firewall.check_traffic(
                source_network,
                destination_network,
                destination_node
            )

            if allowed:

                delivered = self.forward_local(
                    destination, raw
                )

                if not delivered:

                    self.send_no_response(
                        source,
                        destination
                    )

            else:

                self.send_firewall_nack(
                    source,
                    destination
                )

        # Global traffic
        else:

            print(f"[CAS {self.network}] "
                  f"Global frame: {source} -> {destination}")

            delivered = self.forward_global(raw)

            if not delivered:

                self.send_no_response(
                    source,
                    destination
                )

    # Handle a connection from a local node
    def handle_node(self, connection):

        address = None

        try:
            # Receive the node's registration address
            registration = self.receive_exact(connection, 1)

            if registration is None:
                return

            address = registration[0]

            if self.get_network(address) != self.network:
                return

            with self.lock:
                self.nodes[address] = connection

            print(f"[CAS {self.network}] "
                  f"Node {address} connected")

            while self.running:

                raw = self.receive_frame(connection)

                if raw is None:
                    break

                # Reject frames with a different source address
                if raw[1] != address:
                    continue
                # Learn the connection associated with the source.
                with self.lock:

                    if self.nodes.get(address) is not connection:
                        continue

                    if self.learned_nodes.get(address) is not connection:

                        self.learned_nodes[address] = connection

                        print(
                            f"[CAS {self.network}] "
                            f"Learned node address {address}"
                        )

                self.frame_queue.put(("node", raw))

        except OSError:
            pass

        finally:

            if address is not None:
                with self.lock:
                    if self.nodes.get(address) is connection:
                        del self.nodes[address]
                    if self.learned_nodes.get(address) is connection:
                        del self.learned_nodes[address]

            connection.close()

    
    # Receive global frames and ACKs from either CCS.
    def receive_from_ccs(self, name, connection):

        try:

            while self.running:

                raw = self.receive_frame(connection)

                if raw is None:
                    break

                destination = raw[0]

                print(
                    f"[CAS {self.network}] "
                    f"Received frame from {name} CCS"
                )

                self.frame_queue.put(("ccs", raw))

        except OSError:
            pass

        finally:

            self.drop_ccs_link(name, connection)


    # Start the CAS server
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

        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen()
        # Periodically check whether the switch should stop.
        self.server_socket.settimeout(0.5)

        print(f"[CAS {self.network}] "
              f"Listening on port {self.port}")

        self.connect_ccs()

        # Start the frame queue processing thread.
        queue_worker = threading.Thread(
            target=self.process_queue,
            daemon=True
        )

        queue_worker.start()

        print(
            f"[CAS {self.network}] "
            "Frame queue worker started"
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
                target=self.handle_node,
                args=(connection,),
                daemon=True
            )

            thread.start()
