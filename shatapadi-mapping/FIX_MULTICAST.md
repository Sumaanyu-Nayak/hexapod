# Instructions to fix LCM multicast issue

## Problem
Your Mac (192.168.0.100) cannot receive multicast packets from the Raspberry Pi.
The router is blocking multicast traffic between devices.

## Solution: Use UDP Unicast

### On Raspberry Pi:

1. Edit publisher/src/lcm_publisher.py, find line ~80-82:
   ```python
   if lcm_url:
       self.lcm_handle = lcm.LCM(lcm_url)
   else:
       self.lcm_handle = lcm.LCM()
   ```

2. Change to:
   ```python
   if lcm_url:
       self.lcm_handle = lcm.LCM(lcm_url)
   else:
       # Use UDP unicast to Mac
       self.lcm_handle = lcm.LCM("udp://192.168.0.100:7667")
   ```

3. Restart the publisher

### On Mac:

The receiver is already configured to listen on port 7667 and will receive the unicast packets.

### Alternative: Pass URL as Parameter

On Raspberry Pi, run publisher with:
```bash
python src/main.py --lcm-url "udp://192.168.0.100:7667"
```

Check if the publisher supports this parameter in main.py.

## Verify it Works

After making changes, on Mac run:
```bash
/opt/anaconda3/envs/hexapod/bin/python /Users/sumaanyu/Programming/ROBOTICS-PROJECTS/Hexapod/bluetooth-electron/shatapadi-mapping/test_lcm_types.py
```

You should see messages being received.
