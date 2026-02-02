import lcm
import ex_t

lc = lcm.LCM("udpm://223.0.0.0:49160?ttl=12")
msg = ex_t.ex_t()
msg.val = 42
lc.publish("try", msg.encode())