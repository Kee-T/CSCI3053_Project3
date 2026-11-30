
"""
test_firewall.py
Tests local and global firewall rules.
"""

from firewall import Firewall

firewall = Firewall("firewall.txt")

print("\n--- Testing Firewall ---")

# Test 1: Global traffic to node 3_5.
result = firewall.check_traffic(1, 3, 5)

print("Global traffic 1_2 -> 3_5:", result)
assert result == False

# Test 2: Global traffic to node 2_4.
result = firewall.check_traffic(1, 2, 4)

print("Global traffic 1_2 -> 2_4:", result)
assert result == False

# Test 3: Global traffic to node 2_8.
result = firewall.check_traffic(3, 2, 8)

print("Global traffic 3_1 -> 2_8:", result)
assert result == False

# Test 4: Global traffic to unrestricted node 1_4.
result = firewall.check_traffic(2, 1, 4)

print("Global traffic 2_3 -> 1_4:", result)
assert result == True

# Test 5: Local traffic inside network 3.
result = firewall.check_traffic(3, 3, 5)

print("Local traffic 3_1 -> 3_5:", result)
assert result == True

# Test 6: Local traffic inside network 2.
result = firewall.check_traffic(2, 2, 4)

print("Local traffic 2_1 -> 2_4:", result)
assert result == True

print("\nAll firewall tests passed!")
