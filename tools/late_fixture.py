"""Isolated synthetic V1 battery for targeted ladder-to-credits tests."""
from binascii import crc_hqx

def seed_ladder(cart):
    # Slot 1 completed First Run and solved all needed Chapter 5 rooms.
    # Use real Continue menus, never alter emulator memory or a player's cart.
    r=bytearray((77,88,7,1,0,0,39,0,0,0,116,0,4,0,1,4,63,2,1))
    r+=crc_hqx(r[1:],0xffff).to_bytes(2,"little")
    battery=bytearray(8192); battery[0x40:0x40+len(r)]=r
    cart.with_suffix(".gbc.ram").write_bytes(battery)
