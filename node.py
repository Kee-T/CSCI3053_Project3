
"""
node.py

Defines an end-user node in the Star of Stars network.
"""

import socket
import threading
import random
import time

from frame import Frame
import config


class Node:

    def __init__(self, network, node):

        self.network = network
        self.node = node

        # Convert network/node into a one-byte address.
        self.address = (network - 1) * 16 + node

        self.host = config.HOST
        self.port = config.CAS_PORTS[network]

        self.input_file = f"node{network}_{node}.txt"
        self.output_file = f"node{network}_{node}output.txt"

        self.connection = None

        self.send_lock = threading.Lock()
        self.state_lock = threading.Lock()

        self.ack_event = threading.Event()
        self.ack_type = None

        self.stop_event = threading.Event()

        # Used by the automatic network execution mode.
        self.start_gate = None
        self.ready_event = threading.Event()
        self.sending_done = threading.Event()

        # Store frames until they receive a positive ACK.
        self.buffer = {}

    def send_bytes(self, raw):

        """Send bytes safely through the TCP connection."""

        with self.send_lock:
            self.connection.sendall(raw)

    def receive_exactly(self, amount):

        """Receive an exact number of bytes."""

        data = b""

        while len(data) < amount:

            part = self.connection.recv(amount - len(data))

            if not part:
                raise ConnectionError("Connection closed")

            data += part

        return data

    def receive_frame(self):

        """Read one complete frame from the TCP connection."""

        header = self.receive_exactly(4)

        size = header[3]

        if size == 0:
            extra = self.receive_exactly(1)
        else:
            extra = self.receive_exactly(size)

        return header + extra

    def send_ack(self, destination, ack_type):

        """Send an ACK or NACK back through the CAS."""

        ack = Frame(
            dst=destination,
            src=self.address,
            ack_type=ack_type
        )

        self.send_bytes(ack.to_bytes())

    def receive_messages(self):

        """
        Continuously receive frames.

        ACK frames notify the sender.
        DATA frames are written to the output file.
        """

        while not self.stop_event.is_set():

            try:

                raw = self.receive_frame()

                # Ignore frames intended for another node.
                if raw[0] != self.address:
                    continue

                try:
                    frame = Frame.from_bytes(raw)

                except ValueError:

                    # A corrupted DATA frame receives CRC_ERROR.
                    if raw[3] != 0:
                        self.send_ack(
                            destination=raw[1],
                            ack_type=Frame.CRC_ERROR
                        )

                    continue

                if frame.is_ack():

                    # Notify the sending thread.
                    with self.state_lock:

                        self.ack_type = frame.ack_type
                        self.ack_event.set()

                else:

                    # Convert the source address into network_node format.
                    source_network = ((frame.src - 1) // 16) + 1
                    source_node = ((frame.src - 1) % 16) + 1

                    # Successfully received DATA.
                    message = (
                        f"{source_network}_{source_node}: "
                        f"{frame.data.decode('utf-8', errors='replace')}\n"
                    )

                    with open(self.output_file, "a") as file:
                        file.write(message)

                    print(
                        f"Node {self.network}_{self.node} "
                        f"received data from address {frame.src}"
                    )

                    # Simulate a dropped acknowledgment.
                    if random.random() < config.ACK_DROP_PROBABILITY:

                        print("Simulating dropped ACK")
                        continue

                    self.send_ack(
                        destination=frame.src,
                        ack_type=Frame.POSITIVE_ACK
                    )

            except (ConnectionError, OSError):

                if not self.stop_event.is_set():
                    print(
                        f"Node {self.network}_{self.node}: "
                        "Connection lost."
                    )

                break

    def transmit(self, destination, data):

        """Transmit a frame and wait for its acknowledgment."""

        frame = Frame(
            dst=destination,
            src=self.address,
            data=data
        )

        raw = frame.to_bytes()

        # Save the original frame in the transmission buffer.
        self.buffer[destination] = raw

        for attempt in range(config.MAX_RETRIES):
            # Stop retransmitting if the network is shutting down.
            if self.stop_event.is_set():
                break

            print(
                f"Node {self.network}_{self.node}: "
                f"Sending to address {destination}, "
                f"attempt {attempt + 1}"
            )

            self.ack_event.clear()

            with self.state_lock:
                self.ack_type = None

            # Simulate a corrupted outgoing frame.
            transmitted = bytearray(raw)

            if random.random() < config.ERROR_PROBABILITY:
                transmitted[2] ^= 1
                print("Simulating frame corruption")

            try:
                self.send_bytes(bytes(transmitted))

            except OSError:
                print("Unable to send frame.")
                break

            # Wait for an ACK or timeout.
            received = self.ack_event.wait(config.ACK_TIMEOUT)

            if not received:

                print("ACK timeout. Retrying...")
                continue

            with self.state_lock:
                response = self.ack_type

            if response == Frame.POSITIVE_ACK:

                print("Positive ACK received.")

                self.buffer.pop(destination, None)
                return True

            elif response == Frame.FIREWALLED:

                print("Frame rejected by firewall.")

                self.buffer.pop(destination, None)
                return False

            elif response == Frame.CRC_ERROR:

                print("CRC error. Retrying...")
                continue

            elif response == Frame.NO_RESPONSE:

                print("AC=00 received. Retrying...")
                continue

            else:

                print("No valid ACK. Retrying...")

        # Maximum attempts reached.
        self.buffer.pop(destination, None)

        print(
            f"ERROR: Maximum retries reached for "
            f"destination {destination}"
        )

        return False

    def process_input(self):

        """Read the input file and transmit its messages."""

        try:

            with open(self.input_file, "r") as file:

                for line in file:

                    line = line.strip()

                    if not line:
                        continue

                    # Expected format: network_node: message
                    destination, separator, message = line.partition(":")

                    if not separator:
                        print("Invalid input line:", line)
                        continue

                    try:

                        dest_network, dest_node = map(
                            int, destination.strip().split("_")
                        )

                        if not 1 <= dest_network <= config.NUM_NETWORKS:
                            raise ValueError

                        if not 1 <= dest_node <= config.MAX_NODES_PER_NETWORK:
                            raise ValueError

                        if (dest_network, dest_node) == (
                            self.network,
                            self.node
                        ):
                            print("A node cannot send data to itself.")
                            continue

                        destination_address = (
                            (dest_network - 1) * 16 + dest_node
                        )

                        self.transmit(
                            destination_address,
                            message.lstrip().encode("utf-8")
                        )

                    except ValueError:

                        print("Invalid destination:", destination)

        except FileNotFoundError:

            print("Input file not found:", self.input_file)

    def run(self):

        """Connect to the CAS and start the node."""

        print(
            f"Node {self.network}_{self.node} "
            f"connecting to CAS on port {self.port}"
        )

        try:

            self.connection = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            self.connection.connect((self.host, self.port))

            # Register this node's address with the CAS.
            self.connection.sendall(bytes([self.address]))

            print(
                f"Node {self.network}_{self.node} connected!"
            )

            # Create an empty output file.
            with open(self.output_file, "w"):
                pass

            # Start the receiving thread.
            receiver = threading.Thread(
                target=self.receive_messages,
                daemon=True
            )

            receiver.start()

            # Notify the main program that this node is ready.
            self.ready_event.set()

            # In automatic mode, wait for all nodes to connect.
            if self.start_gate is not None:

                while not self.start_gate.wait(0.2):

                    if self.stop_event.is_set():
                        return

            if self.stop_event.is_set():
                return

            # Process outgoing messages.
            self.process_input()

            # Notify the main program that sending is finished.
            self.sending_done.set()

            # Keep the node active to receive incoming frames.
            print("Waiting for incoming messages...")

            while not self.stop_event.is_set():

                if not receiver.is_alive():
                    break

                time.sleep(1)

        except KeyboardInterrupt:

            print("\nNode shutting down...")

        except ConnectionRefusedError:

            print(
                f"Could not connect to CAS on port {self.port}. "
                "Make sure the CAS is running."
            )

        except OSError as error:

            print("Node connection error:", error)

        finally:

            self.stop_event.set()

            if self.connection:
                self.connection.close()

            print(
                f"Node {self.network}_{self.node} stopped."
            )