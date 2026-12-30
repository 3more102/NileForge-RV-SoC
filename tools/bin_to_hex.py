"""Convert a little-endian RV32 binary to padded 4KiB ROM hex."""
import argparse
from pathlib import Path
def convert(data):
    if len(data)%4 or len(data)>4096:raise ValueError("expected word-aligned binary <=4096 bytes")
    words=[int.from_bytes(data[i:i+4],"little") for i in range(0,len(data),4)]
    return "".join(f"{w:08x}\n" for w in words+[0x00100073]*(1024-len(words)))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("binary");p.add_argument("output")
    a=p.parse_args();Path(a.output).write_text(convert(Path(a.binary).read_bytes()))
