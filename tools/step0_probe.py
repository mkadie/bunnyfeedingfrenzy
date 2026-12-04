# Step-0 probe for the Tufty 2350 (handoff section 6): run with
#   mpremote run tools/step0_probe.py
# Read-only: prints firmware, I2C devices on the Qw/ST bus, IMU readings.
import sys, os, time, gc
import badgeware  # installs badge/screen/font/... as bare-name builtins
print("version:", sys.version)
print("impl:", sys.implementation)
print("uname:", os.uname())
gc.collect(); print("mem_free:", gc.mem_free())
try:
    print("apps:", os.listdir("/system/apps"))
except Exception as e:
    print("apps: ?", e)
from machine import I2C, Pin  # after `import badgeware`: the Qw/ST port is live only then
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000, timeout=50_000)
print("i2c0 scan:", [hex(a) for a in i2c.scan()])
try:
    import lsm6ds3
    imu = lsm6ds3.LSM6DS3(i2c, mode=lsm6ds3.NORMAL_MODE_104HZ)
    for _ in range(3):
        print("imu:", imu.get_readings())
        time.sleep_ms(200)
except Exception as e:
    print("imu: error", repr(e))
print("badge.mode():", badge.mode())
print("fonts:", [n for n in dir(font) if not n.startswith("_")])
