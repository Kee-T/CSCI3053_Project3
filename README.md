CSCI/IT 3053 - Introduction to Computer Networks
Project #3 - Star of Stars (SoSs) with Bridge and Firewall
Theryn Kee
New Mexico Tech
Fall 2026

Group Information
-----------------

Group members: Theryn Kee

Group number: [ADD GROUP NUMBER]

Git repository: [ADD REPOSITORY LINK]

Project Description
-------------------

This project is a continuation of Project #2. The purpose of this project is to implement a Star of Stars network using TCP/IP sockets and Python.

The network contains three arm-end star networks (ASs). Each AS has its own core switch (CAS), which connects the end-user nodes. The CAS switches connect to a central core switch (CCS) for global communication between different networks.

The CAS switches handle local communication, frame flooding, address learning, and bridging. The CCS handles global communication and network-level firewalling. A Shadow CCS is also implemented to provide backup communication if the primary CCS fails.

The project uses object-oriented programming, TCP sockets, threads, FIFO queues, forwarding tables, and binary frames.

Project Files
-------------

| File | Description |
|---|---|
| main.py | Main program that processes command-line arguments and starts network components. |
| network_runner.py | Automatically creates, starts, manages, and shuts down the network objects and threads. |
| config.py | Contains network configuration, ports, timeout values, retry limits, and error probabilities. |
| frame.py | Creates, encodes, and decodes binary DATA and ACK frames. Also calculates and verifies the checksum. |
| node.py | Implements end-user nodes, file operations, buffering, acknowledgments, and retransmission. |
| cas_switch.py | Implements local forwarding, flooding, address learning, firewalling, bridging, and CCS failover. |
| ccs_switch.py | Implements global forwarding, firewall table distribution, network-level firewalling, and forwarding table learning. |
| shadow_ccs.py | Implements the backup CCS using inheritance from the primary CCS class. |
| firewall.py | Reads and checks firewall rules. |
| firewall.txt | Contains the network firewall restrictions. |
| test_frame.py | Tests binary frame encoding, decoding, acknowledgments, and checksum errors. |
| test_config.py | Tests and displays the network configuration. |
| test_firewall.py | Tests local and global firewall permissions. |
| Makefile | Provides build automation, testing, and network execution commands. |
| README.md | Contains project documentation, instructions, feature checklist, and known bugs. |
| nodex_y.txt | Contains outgoing messages for an individual node. |

Network Configuration
---------------------

| Setting | Value |
|---|---|
| Programming language | Python 3 |
| Host | 127.0.0.1 |
| Maximum configured networks | 3 |
| Nodes per network | 2-16 in automatic mode |
| Primary CCS port | 5000 |
| CAS 1 port | 5001 |
| CAS 2 port | 5002 |
| CAS 3 port | 5003 |
| Shadow CCS port | 5004 |
| ACK timeout | 2 seconds |
| Maximum transmission attempts | 5 |
| Frame corruption probability | 5% |
| ACK drop probability | 5% |

Each node is identified using its network number and local node number.

The binary address is calculated using:

    address = (network - 1) * 16 + node

For example, node 2_1 has binary address 17, and node 3_4 has binary address 36.

The network and node numbers can be recovered using:

    network = ((address - 1) // 16) + 1
    node = ((address - 1) % 16) + 1

Frame Format Specification
--------------------------

Frames are transmitted across TCP sockets in binary format. Python objects are not serialized or sent as strings across the network.

DATA frame:

    [DST][SRC][CRC][SIZE][DATA]

ACK frame:

    [DST][SRC][CRC][0][ACK TYPE]

| Field | Size | Acceptable Values | Description |
|---|---|---|---|
| DST | 1 byte | 1-255 | Destination address. |
| SRC | 1 byte | 1-255 | Source address. |
| CRC | 1 byte | 0-255 | Checksum used for detecting corrupted frames. |
| SIZE/ACK | 1 byte | 0-255 | Number of data bytes. Zero indicates an ACK frame. |
| ACK TYPE | 1 byte | 0-3 | Acknowledgment code. Present only in ACK frames. |
| DATA | 1-255 bytes | Binary data | Message payload. Present only in DATA frames. |

The DATA frame has a four-byte header followed by the message data. An ACK frame contains five bytes.

Checksum Calculation

The CRC field follows the checksum algorithm specified in the project instructions. The CRC byte is initially set to zero, and all bytes in the frame are added together. The result is truncated to one byte.

    CRC = sum(frame_bytes) % 256

The destination node repeats this calculation and compares the calculated checksum with the received CRC field.

ACK Codes

| Binary | Decimal | Meaning |
|---|---|---|
| 00 | 0 | No response. Retransmit the frame. |
| 01 | 1 | CRC error. Retransmit the frame. |
| 10 | 2 | Firewalled. Remove the frame from the buffer without retransmitting. |
| 11 | 3 | Positive ACK. Remove the successfully transmitted frame from the buffer. |

Additional Internal Protocol Messages

The project uses additional initialization and synchronization messages between network components.

Node and CAS registration uses one byte containing the node address or network number.

Firewall table distribution uses a four-byte unsigned big-endian length followed by the firewall file contents.

Forwarding table synchronization uses the following five-byte internal control message:

    [0][SRC][0][0][0]

The first byte is zero, which distinguishes the control message from valid DATA and ACK frames. The second byte contains the source address used to update the Shadow CCS forwarding table.

These internal control messages are not forwarded to end-user nodes.

Build and Compilation Instructions
----------------------------------

The project requires Python 3 and GNU Make. No additional Python packages are required.

Check the Python source files:

    make

or:

    make check

Run the unit tests:

    make test

Display the available commands:

    make help

Remove generated Python cache files:

    make clean

Running the Network Automatically
---------------------------------

The automatic execution mode allows the number of networks and nodes per network to be selected using command-line arguments.

Example:

    python3 main.py auto 3 2

This creates three networks with two nodes in each network.

The same command can be executed using the Makefile:

    make run NETWORKS=3 NODES=2

To create three networks with five nodes per network:

    make run NETWORKS=3 NODES=5

To create three networks with 16 nodes per network:

    make run NETWORKS=3 NODES=16

An input file must exist for every selected node before starting automatic execution. Receive-only nodes can have empty input files.

The main program starts the central switches first, followed by the CAS switches and end-user nodes.

A threading event prevents nodes from sending messages before all required connections have been established.

After every node finishes processing its input file, the program shuts down the nodes, CAS switches, and central switches. The program then exits automatically.

Sample input files are provided in samples/auto_3x2.

To copy the sample files into the project directory and run
the network:

    cp samples/auto_3x2/*.txt .
    make run NETWORKS=3 NODES=2

The network automatically shuts down after all nodes finish
processing their input files.

Running Individual Components
-----------------------------

Individual components can also be started manually in separate terminals. This is useful for debugging and demonstrating Shadow CCS failover.

Start the primary CCS:

    make ccs

Start the Shadow CCS:

    make shadow

Start the three CAS switches in separate terminals:

    make cas NETWORK=1
    make cas NETWORK=2
    make cas NETWORK=3

Start a destination node:

    make node NETWORK=3 NODE=4

Start a source node:

    make node NETWORK=1 NODE=1

The destination node should be started before the source node.

In manual mode, nodes remain running after processing their input files so they can continue receiving messages.

Press Control+C to stop each component.

Input and Output Files
----------------------

The input file format is:

    nodex_y.txt

The value x represents the network number, and y represents the node number.

Each line contains a destination address followed by the message.

Example node2_1.txt:

    1_2: ABCDEFG
    3_4: 1234567
    2_6: This data will be sent to node 2_6.

The output file format is:

    nodex_youtput.txt

For example, when node 1_2 receives ABCDEFG from node 2_1, its output file contains:

    2_1: ABCDEFG

Nodes check the destination address before processing incoming frames. Frames addressed to other nodes are ignored.

Local Communication
-------------------

Local communication occurs when both the source and destination addresses belong to the same CAS.

The CAS checks its preloaded local address table to determine whether the destination is local or global.

The CAS processes local traffic using its firewall rules and forwarding table. If the destination has not been learned, the CAS floods the frame to other connected local nodes.

Only the intended destination accepts the frame.

After receiving traffic from a node, the CAS learns the node's source address and associated socket connection. Future frames can then be forwarded directly to that node.

Acknowledgments are returned through the local CAS without using the CCS.

Global Communication
--------------------

Global communication occurs when the destination address belongs to another network.

The source CAS forwards the frame to the CCS.

The CCS checks the network-wide firewall rules before forwarding the frame. If the destination network is allowed, the CCS uses its forwarding table to locate the destination CAS.

When the destination network has not been learned, the CCS floods the frame to other registered CAS switches.

CAS switches ignore incoming frames that are not addressed to their own networks.

The destination CAS checks its received firewall rules before forwarding the frame to the destination node.

The destination node sends an acknowledgment back through its CAS, the CCS, and the source CAS.

Frame Queues and Threading
--------------------------

The CAS and CCS switches each maintain a FIFO frame queue using Python's queue.Queue class.

Worker threads receive complete binary frames from socket connections and place them in the queue.

A separate processing thread removes frames from the queue and performs forwarding and firewall operations.

Thread locks are used to protect shared forwarding tables and prevent simultaneous writes from interfering with socket communication.

Firewall Implementation
-----------------------

The firewall rules are loaded from firewall.txt during CCS initialization.

The current firewall file contains:

    3_5: local
    2_#: local

The rule 3_5: local means that node 3_5 accepts local traffic but rejects incoming global traffic.

The rule 2_#: local means that Network 2 accepts local traffic but rejects incoming global traffic.

The CCS enforces network-wide restrictions.

The destination CAS enforces individual node restrictions using the firewall rules received from the CCS.

The destination CAS also checks network-wide restrictions as an additional precaution.

The CCS distributes the firewall table to every CAS during initialization. Each CAS stores its received table in a separate file:

    cas1_firewall.txt
    cas2_firewall.txt
    cas3_firewall.txt

When a DATA frame violates a firewall rule, an ACK frame with AC=10 is returned to the source node.

Firewall-rejected frames are removed from the transmission buffer without retransmission.

Error Detection and Retransmission
---------------------------------

When a node sends a DATA frame, a copy of the original binary frame is stored in its transmission buffer.

The sending node waits for an acknowledgment.

A 5% probability is used to simulate corruption of the outgoing frame's CRC field.

The receiving node has a 5% probability of dropping its positive acknowledgment.

If the sending node receives AC=01, AC=00, or does not receive an acknowledgment before the timeout, it retransmits the frame.

If the maximum number of transmission attempts is reached, the frame is removed from the buffer and an error message is displayed.

CAS and CCS switches can generate AC=00 when they determine that the intended destination is unavailable or when forwarding fails.

Shadow CCS Implementation
-------------------------

The Shadow CCS inherits the forwarding and firewall functionality of the primary CCS.

Each CAS connects to both central switches during initialization.

The CAS verifies that the firewall tables received from both switches match.

During normal operation, global DATA and ACK frames are forwarded through the primary CCS.

The CAS sends internal synchronization messages to the Shadow CCS to keep its learned forwarding entries updated.

The Shadow CCS maintains its own socket connections and forwarding table but does not forward duplicate DATA frames during normal operation.

When the primary CCS connection closes, the CAS automatically removes the failed connection and begins forwarding global traffic through the Shadow CCS.

The Shadow CCS continues enforcing the firewall rules after failover.

Shadow CCS Demonstration
------------------------

Start the primary CCS, Shadow CCS, and all three CAS switches.

Create a message in node1_1.txt:

    3_4: Message before primary failure

Create an empty node3_4.txt file.

Start node 3_4 and then node 1_1 in separate terminals.

Verify the message in node3_4output.txt.

Stop the primary CCS using Control+C.

The CAS switches should report:

    FAILOVER: Switched to Shadow CCS

Stop only the source node and change its input file to:

    3_4: Message after primary failure

Restart the source node.

The destination node should receive the second message without restarting its CAS or the Shadow CCS.

Testing
-------

The project was tested during development on macOS.

The following tests were completed:

- Binary DATA frame encoding and decoding.
- Binary ACK frame encoding and decoding.
- CRC checksum error detection.
- Local communication.
- Global communication.
- Node registration.
- CAS registration.
- Frame buffering.
- Positive ACK handling.
- Firewall NACK handling.
- CRC error retransmission.
- Dropped ACK retransmission.
- Maximum transmission attempt handling.
- CAS AC=00 responses for unavailable destinations.
- CCS AC=00 responses for unavailable destination networks.
- Firewall table distribution.
- Individual node firewall restrictions.
- Network-wide firewall restrictions.
- Local communication to restricted nodes.
- Outgoing communication from restricted networks.
- Automatic network instantiation.
- Automatic network shutdown.
- CAS and CCS frame queues.
- Frame flooding.
- Source address learning.
- Direct forwarding after address learning.
- Rejection of frames addressed to unintended nodes.
- Shadow CCS failover.
- Shadow CCS forwarding table synchronization.
- Communication after primary CCS failure.
- Firewall enforcement through the Shadow CCS.
- Makefile build, test, and execution commands.

Additional compatibility testing on the NMT CS Linux machines: [UPDATE AFTER TESTING]

Feature Checklist
-----------------

| Feature | Status/Description |
|---|---|
| Project compiles and builds without warnings or errors | Complete on macOS. Linux testing pending. |
| Switch class | Complete. Separate CAS, CCS, and Shadow CCS classes are implemented. |
| CAS, CCS switches have a frame queue and read/write appropriately | Complete. FIFO queues and processing threads are implemented. |
| CAS, CCS switches allow multiple connections | Complete. Each connection is handled using worker threads. |
| CAS, CCS switches flood frames when they do not know the destination | Complete. Unknown destinations are flooded to other registered connections. |
| CAS, CCS switches learn destinations and forward packets only to the required port | Complete. Source address learning enables direct forwarding. |
| CAS connects to CCS | Complete. Each CAS connects to the primary and Shadow CCS. |
| CAS receives local firewall rules | Complete. Firewall tables are distributed during initialization. |
| CAS sends AC=00 back | Partial. AC=00 is generated for unavailable destinations and forwarding failures. Missing ACKs are otherwise handled by the source node's timeout. |
| CAS forwards traffic and ACKs properly | Complete. Local and global forwarding were tested. |
| CCS switch opens the firewall file and gets the rules | Complete. Reads firewall.txt during initialization. |
| CCS passes global traffic | Complete. Global traffic is forwarded to the destination CAS. |
| CCS does the global firewalls | Complete. Network-wide firewall restrictions are enforced. |
| CCS sends AC=00 back | Partial. AC=00 is generated for unavailable destination CAS switches. Independent switch-level ACK timers are not implemented. |
| CCS Shadow switches run and test properly | Complete for tested primary disconnection and backup forwarding scenarios. Forwarding entries are synchronized using internal control messages. |
| Node class | Complete for the tested node communication, file handling, buffering, and retransmission requirements. |
| Nodes instantiate and open connections to the switch | Complete. Manual and automatic instantiation are supported. |
| Nodes open their input files and send data to the switch | Complete. Input files follow the nodex_y.txt format. |
| Nodes open their output files and save received data | Complete. Output files contain the source network and node number followed by the message. |
| Node will sometimes drop acknowledgment | Complete. A 5% ACK drop probability is implemented. |
| Node will sometimes create erroneous frame | Complete. A 5% frame corruption probability is implemented. |
| Node will sometimes reject traffic | Complete. Nodes reject corrupted frames and ignore frames addressed to other nodes. |

Additional Features

| Feature | Status/Description |
|---|---|
| Automatic network instantiation from command-line arguments | Complete. Supports one to three networks and two to 16 nodes per network. |
| Automatic clean shutdown | Complete for tested scenarios. |
| Binary frame format | Complete. DATA and ACK frames use the specified binary fields. |
| Required checksum algorithm | Complete. Uses the sum of frame bytes truncated to one byte. |
| Local and global firewall separation | Complete for the specified firewall rule formats. |
| Shadow CCS forwarding table synchronization | Partial. Learned forwarding information is synchronized, but queued frames and other transient state are not replicated. |
| Automatic failback | Missing. A restarted primary CCS is not automatically reconnected. |
| CAS switch backup | Missing. The backup implementation protects the central CCS, not individual CAS switches. |

Known Bugs and Limitations
-------------------------

1. The specified frame format does not contain sequence numbers. If an acknowledgment is dropped, a retransmitted DATA frame may be written to the output file more than once.

2. AC=00 is generated when a switch detects that a destination is unavailable or that forwarding failed. Independent switch-level timers for missing destination acknowledgments are not implemented. The source node handles missing ACKs using its timeout mechanism.

3. The Shadow CCS maintains synchronized forwarding information but does not replicate pending frame queues. Frames in transit during a primary CCS failure may require retransmission.

4. Automatic failover detects TCP connection closure or socket errors. A primary switch that freezes without closing its TCP connections may not be detected immediately.

5. Automatic reconnection and failback to a restarted primary CCS are not implemented.

6. Firewall tables are distributed during initialization. Live updates to firewall.txt require restarting the network components.

7. Unknown destinations cause flooding. Although unintended nodes discard these frames, the raw data is still sent to other connections during flooding.

8. The firewall supports the local restriction formats specified in the project instructions rather than arbitrary source and destination firewall policies.

9. The project supports up to 16 nodes per network through its configuration and command-line arguments. Maximum-capacity testing is pending.

10. Automatic shutdown closes the component sockets and joins the main component threads. Individual daemon worker threads are not all explicitly joined.

11. A successful automatic execution exit status indicates that the network finished running and shut down. It does not guarantee that every message was delivered successfully.

12. Separate backup switches for the individual CAS switches are not implemented.

Git Repository Statistics
-------------------------

Repository: https://github.com/kee-t/CSCI3053_Project3

Branch: main

Contributor: Theryn Kee

The initial commit contains the implemented Star of Stars network, including the node and switch classes, firewall implementation, frame encoding and decoding, Shadow CCS, automatic network runner, unit tests, sample input files, Makefile, and project documentation.

Git was used for version control and storing the project source code on GitHub.


References
----------

1. CSCI/IT 3053 Project #3 assignment specification, Star of Stars (SoSs) with Bridge and Firewall, New Mexico Tech, Fall 2026.

2. Previous CSCI/IT 3053 Project #2 implementation and course materials.

3. Python 3 standard library documentation: https://docs.python.org/3/

4. Python socket documentation: https://docs.python.org/3/library/socket.html

5. Python threading documentation: https://docs.python.org/3/library/threading.html

6. Python queue documentation: https://docs.python.org/3/library/queue.html

Conclusion
----------

This project implements a Star of Stars network using TCP/IP sockets and Python.

The CAS switches handle local communication and bridge global traffic to the CCS. The CCS provides global forwarding, firewall enforcement, and firewall rule distribution.

The nodes support binary frames, acknowledgments, buffering, checksum verification, and retransmission.

The Shadow CCS provides backup global communication when the primary CCS connection fails. Forwarding table synchronization allows the backup switch to maintain learned routing information during normal operation.

The project also supports automatic network instantiation and shutdown using command-line arguments.