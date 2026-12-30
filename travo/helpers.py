import struct


def vector(x):
    return "(" + "; ".join("%.7g" % v for v in x) + ")"


def pk(fmt, *args):
    return struct.pack("<" + fmt, *args)
