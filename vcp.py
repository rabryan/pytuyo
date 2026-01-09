#!/usr/bin/python3

# virtual serial port

import os,sys,pty,serial,time,logging,usb

log = logging.getLogger(__name__)
d = usb.core.find(idVendor=0x0fe7, idProduct=0x4001)

if d is None:
    log.error("No Mitutoyo device matching 0fe7:4001 found")
    sys.exit(1)

if d.is_kernel_driver_active(0):
    d.detach_kernel_driver(0)
#except usb.USBError as e:
#    pass # kernel driver is already detached
#    #log.warning(str(e))

d.reset()
d.set_configuration(1)
c = d.get_active_configuration()
epin = d.get_active_configuration().interfaces()[0].endpoints()[0]
bmRequestType=0x40 # Vendor Host-to-Device
bRequest=0x01
wValue=0xA5A5
wIndex=0
d.ctrl_transfer(bmRequestType, bRequest, wValue, wIndex)

bmRequestType=0xC0 # Vendor Device-to-Host
bRequest=0x02
wValue=0
wIndex=0
length=1
res1 = d.ctrl_transfer(bmRequestType, bRequest, wValue, wIndex, length)
log.debug("Device Vendor resp: {}".format(res1))

bmRequestType=0x40 #0b01000000
bRequest=0x03
wValue=0
wIndex=0
data = b"1\r"
d.ctrl_transfer(bmRequestType, bRequest, wValue, wIndex, data)

MAX_PKT=64
reading = epin.read(MAX_PKT)
print(reading)
print(bytes(reading))

tty0tty=0 # use pty (can't reopen)
#tty0tty=1 # use tty0tty kernel module (can reopen)
if tty0tty:
  m_name="/dev/tnt0"
  s_name="/dev/tnt1"
  m_serial=serial.Serial(m_name)
else: # pty
  master,slave=pty.openpty()
  m_name=os.ttyname(master) # translate fd to file name
  s_name=os.ttyname(slave) # translate fd to file name
  print("this is proof-of-concept virtual serial port.")
  print("once",s_name,"is closed",s_name,"can't be reopened.")
  print("after closing",s_name,"vcp.py has to be restarted.")
  print("to support reopen, install kernel module:")
  print("git clone https://github.com/lcgamboa/tty0tty")
print("Mitutoyo virtual serial port:",s_name)
print("usage:")
print("screen",s_name)
print("type: 1 <ENTER>")
while True:
  data=b""
  rdata=b""
  while rdata!=b"\r":
    if tty0tty:
      rdata=m_serial.read(1)
    else:
      rdata=os.read(master,1)
    data+=rdata
  bmRequestType=0x40 #0b01000000
  bRequest=0x03
  wValue=0
  wIndex=0
  #data = b"1\r"
  print(data)
  try:
    d.ctrl_transfer(bmRequestType, bRequest, wValue, wIndex, data)
    reading = epin.read(MAX_PKT)
    print(bytes(reading))
    if tty0tty:
      m_serial.write(reading)
    else:
      os.write(master,reading)
  except:
    # if slave passes some unsupported string
    # USB error will terminate the transfer
    # this try/except loop ignores USB error and
    # keeps vcp running
    pass

# FIXME if this is executed
# keyboard remains is nearly unuseable
# like all keys are pressed simultaneously
# user still needs to unplug USB device
usb.util.dispose_resources(d)
d.attach_kernel_driver(0)
