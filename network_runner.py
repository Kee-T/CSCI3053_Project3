
# network_runner.py
# Automatic execution of the Star of Stars network.

import socket
import threading
import time
import os

from node import Node
from cas_switch import CASSwitch
from ccs_switch import CCSSwitch
from shadow_ccs import ShadowCCS


# Safely close a TCP socket.
def close_socket(connection):

    if connection is None:
        return

    try:
        connection.shutdown(socket.SHUT_RDWR)

    except OSError:
        pass

    try:
        connection.close()

    except OSError:
        pass


# Check whether a central switch is ready.
def is_listening(component):

    return component.listening_event.is_set()


# Automatically create and run the entire network.
def run_network(num_networks, nodes_per_network):

    print("\n--- Star of Stars Network ---")
    print(f"Number of networks: {num_networks}")
    print(f"Nodes per network: {nodes_per_network}")
    print(f"Total nodes: {num_networks * nodes_per_network}")

    # Verify that all required input files exist.
    for network in range(1, num_networks + 1):

        for number in range(1, nodes_per_network + 1):

            filename = f"node{network}_{number}.txt"

            if not os.path.isfile(filename):

                print(f"ERROR: Missing input file: {filename}")
                return 1

    # Instantiate the central switches.
    primary = CCSSwitch()
    shadow = ShadowCCS()

    # Instantiate the CAS switches.
    cas_switches = [
        CASSwitch(network)
        for network in range(1, num_networks + 1)
    ]

    # Instantiate the end-user nodes.
    nodes = []

    for network in range(1, num_networks + 1):

        for number in range(1, nodes_per_network + 1):

            nodes.append(Node(network, number))

    # Prevent nodes from sending before everyone connects.
    start_gate = threading.Event()

    for node in nodes:
        node.start_gate = start_gate

    central_threads = []
    cas_threads = []
    node_threads = []

    errors = []

    # Start a component inside a worker thread.
    def start_component(component):

        def worker():

            try:
                component.run()

            except Exception as error:

                errors.append(str(error))
                print("Component error:", error)

        thread = threading.Thread(
            target=worker,
            daemon=True
        )

        thread.start()

        return thread

    # Wait for a component or group of components.
    def wait_for(condition, description,
                 workers, timeout=10):

        start_time = time.monotonic()

        while not condition():

            if errors:
                raise RuntimeError(errors[0])

            if any(not thread.is_alive()
                   for thread in workers):

                raise RuntimeError(
                    f"Component stopped during {description}"
                )

            if timeout is not None:

                elapsed = time.monotonic() - start_time

                if elapsed >= timeout:

                    raise RuntimeError(
                        f"Timeout during {description}"
                    )

            time.sleep(0.05)

        if errors:
            raise RuntimeError(errors[0])

    # Verify the central switch forwarding tables.
    def central_ready(switch):

        with switch.lock:

            return all(
                network in switch.gft
                for network in range(1, num_networks + 1)
            )

    # Verify that all CAS switches have connected.
    def all_cas_ready():

        for cas in cas_switches:

            if cas.firewall is None:
                return False

            with cas.ccs_lock:

                if "primary" not in cas.ccs_links:
                    return False

                if "shadow" not in cas.ccs_links:
                    return False

        return (
            central_ready(primary)
            and central_ready(shadow)
        )

    # Verify that every node is registered with its CAS.
    def all_nodes_ready():

        for node in nodes:

            if not node.ready_event.is_set():
                return False

            cas = cas_switches[node.network - 1]

            with cas.lock:

                if node.address not in cas.nodes:
                    return False

        return True

    # Shut down an end-user node.
    def stop_node(node):

        node.stop_event.set()
        node.ack_event.set()

        close_socket(node.connection)

    # Shut down a CAS switch.
    def stop_cas(cas):

        cas.running = False

        close_socket(cas.server_socket)

        with cas.lock:

            connections = list(cas.nodes.values())

        for connection in connections:
            close_socket(connection)

        with cas.ccs_lock:

            connections = list(cas.ccs_links.values())

        for connection in connections:
            close_socket(connection)

    # Shut down a central switch.
    def stop_central(switch):

        switch.running = False

        close_socket(switch.server_socket)

        with switch.lock:

            connections = list(switch.gft.values())

        for connection in connections:
            close_socket(connection)

    # Wait for component threads to terminate.
    def join_threads(threads):

        success = True

        for thread in threads:

            thread.join(timeout=3)

            if thread.is_alive():

                print("WARNING: Component did not stop.")
                success = False

        return success

    status = 0

    try:

        print("\nStarting central switches...")

        central_threads.append(
            start_component(primary)
        )

        central_threads.append(
            start_component(shadow)
        )

        wait_for(
            lambda: (
                is_listening(primary)
                and is_listening(shadow)
            ),
            "central switch initialization",
            central_threads
        )

        print("\nStarting CAS switches...")

        for cas in cas_switches:

            cas_threads.append(
                start_component(cas)
            )

        wait_for(
            all_cas_ready,
            "CAS registration",
            central_threads + cas_threads
        )

        print("\nStarting end-user nodes...")

        for node in nodes:

            node_threads.append(
                start_component(node)
            )

        wait_for(
            all_nodes_ready,
            "node registration",
            central_threads + cas_threads + node_threads
        )

        print("\nAll nodes are connected.")
        print("Beginning network transmissions...\n")

        # Allow every node to begin transmitting.
        start_gate.set()

        # Wait until every node finishes its input file.
        wait_for(
            lambda: all(
                node.sending_done.is_set()
                for node in nodes
            ),
            "node transmissions",
            central_threads + cas_threads + node_threads,
            timeout=None
        )

        print("\nAll nodes finished sending data.")

    except KeyboardInterrupt:

        print("\nNetwork interrupted.")
        status = 130

    except Exception as error:

        print("\nNetwork error:", error)
        status = 1

    finally:

        print("\nShutting down nodes...")

        for node in nodes:
            stop_node(node)

        start_gate.set()

        if not join_threads(node_threads):
            status = 1

        print("\nShutting down CAS switches...")

        for cas in cas_switches:
            stop_cas(cas)

        if not join_threads(cas_threads):
            status = 1

        print("\nShutting down central switches...")

        stop_central(primary)
        stop_central(shadow)

        if not join_threads(central_threads):
            status = 1

        if errors and status == 0:
            status = 1

        if status == 0:

            print("\nNetwork shut down successfully.")

        else:

            print("\nNetwork stopped with errors.")

    return status
