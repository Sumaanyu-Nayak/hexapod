# import lcm
# import ex_t

# lc = lcm.LCM("udpm://223.0.0.0:49160?ttl=12")
# def handler(channel, msg):
#     ex = ex_t.ex_t.decode(msg)
#     print("Received message on channel \"%s\": %d" % (channel, ex.val))
# subscription = lc.subscribe("try", handler)
# while True:
#     lc.handle()


import lcm
from exlcm import example_t

def my_handler(channel, data):
    msg = example_t.decode(data)
    print("Received message on channel \"%s\"" % channel)
    print("   timestamp   = %s" % str(msg.timestamp))
    print("   position    = %s" % str(msg.position))
    print("   orientation = %s" % str(msg.orientation))
    print("   ranges: %s" % str(msg.ranges))
    print("   name        = '%s'" % msg.name)
    print("   enabled     = %s" % str(msg.enabled))
    print("")

lc = lcm.LCM("udpm://239.255.76.67:7667?ttl=255")
subscription = lc.subscribe("EXAMPLE", my_handler)

try:
    while True:
        lc.handle()
except KeyboardInterrupt:
    pass