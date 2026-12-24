"""读 PNG 头里的宽高"""
import struct


def size(p):
    with open(p, 'rb') as f:
        return struct.unpack('>II', f.read(24)[16:24])
