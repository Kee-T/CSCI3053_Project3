
# Makefile
# CSCI/IT 3053 - Project 3
# Star of Stars Network

PYTHON = python3
NETWORK = 1
NODE = 1
NETWORKS = 3
NODES = 2

.PHONY: all check test run ccs shadow cas node clean help

# Default target
all: check

# Check all Python source files
check:
	$(PYTHON) -m py_compile frame.py config.py firewall.py node.py cas_switch.py ccs_switch.py shadow_ccs.py network_runner.py main.py
	@echo "All Python files passed syntax checks."

# Run unit tests
test: check
	$(PYTHON) test_frame.py
	$(PYTHON) test_config.py
	$(PYTHON) test_firewall.py
	@echo "All unit tests completed."

# Automatically start and stop the entire network
run:
	$(PYTHON) main.py auto $(NETWORKS) $(NODES)

# Start primary CCS
ccs:
	$(PYTHON) main.py ccs

# Start Shadow CCS
shadow:
	$(PYTHON) main.py shadow

# Start a CAS switch
cas:
	$(PYTHON) main.py cas $(NETWORK)

# Start an end-user node
node:
	$(PYTHON) main.py node $(NETWORK) $(NODE)

# Remove generated Python cache files
clean:
	rm -rf __pycache__
	@echo "Python cache files removed."

# Display available commands
help:
	@echo "Star of Stars Network - Project 3"
	@echo "make                       - Check Python syntax"
	@echo "make check                 - Check Python syntax"
	@echo "make test                  - Run unit tests"
	@echo "make run                   - Run 3 networks with 2 nodes each"
	@echo "make run NETWORKS=3 NODES=5 - Run 3 networks with 5 nodes each"
	@echo "make ccs                   - Start primary CCS"
	@echo "make shadow                - Start Shadow CCS"
	@echo "make cas NETWORK=1         - Start CAS 1"
	@echo "make node NETWORK=1 NODE=2 - Start Node 1_2"
	@echo "make clean                 - Remove Python cache files"
	@echo "make help                  - Display available commands"
