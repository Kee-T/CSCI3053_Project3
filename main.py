
# main.py
# Main program for Project 3: Star of Stars Network

import argparse
import config

from node import Node
from cas_switch import CASSwitch
from ccs_switch import CCSSwitch
from shadow_ccs import ShadowCCS
from network_runner import run_network


def main():

    parser = argparse.ArgumentParser(
        description="Star of Stars Network"
    )

    subparsers = parser.add_subparsers(
        dest="component",
        required=True
    )

    # Primary CCS
    subparsers.add_parser(
        "ccs",
        help="Start the primary CCS"
    )

    # Shadow CCS
    subparsers.add_parser(
        "shadow",
        help="Start the Shadow CCS"
    )

    # CAS switch
    cas_parser = subparsers.add_parser(
        "cas",
        help="Start a CAS switch"
    )

    cas_parser.add_argument(
        "network",
        type=int,
        choices=range(1, config.NUM_NETWORKS + 1)
    )

    # End-user node
    node_parser = subparsers.add_parser(
        "node",
        help="Start an end-user node"
    )

    node_parser.add_argument(
        "network",
        type=int,
        choices=range(1, config.NUM_NETWORKS + 1)
    )

    node_parser.add_argument(
        "node",
        type=int,
        choices=range(
            1, config.MAX_NODES_PER_NETWORK + 1
        )
    )

    # Automatic execution of the entire network.
    auto_parser = subparsers.add_parser(
        "auto",
        help="Automatically start and stop the network"
    )

    auto_parser.add_argument(
        "networks",
        type=int,
        choices=range(1, config.NUM_NETWORKS + 1)
    )

    auto_parser.add_argument(
        "nodes",
        type=int,
        choices=range(
            2, config.MAX_NODES_PER_NETWORK + 1
        )
    )
    
    args = parser.parse_args()

    # Run the entire network automatically.
    if args.component == "auto":

        raise SystemExit(
            run_network(args.networks, args.nodes)
        )

    # Create the selected network component
    if args.component == "ccs":

        print("Starting Primary CCS...")
        component = CCSSwitch()

    elif args.component == "shadow":

        print("Starting Shadow CCS...")
        component = ShadowCCS()

    elif args.component == "cas":

        print(f"Starting CAS {args.network}...")
        component = CASSwitch(args.network)

    elif args.component == "node":

        print(f"Starting Node "
              f"{args.network}_{args.node}...")

        component = Node(args.network, args.node)

    # Run the selected component
    try:

        component.run()

    except KeyboardInterrupt:

        print("\nComponent shutting down...")


if __name__ == "__main__":
    main()
