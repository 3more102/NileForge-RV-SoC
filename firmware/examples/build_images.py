from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sdk.emitter import *
BASE=Path(__file__).resolve().parents[1]/"images"
def demo():
    p=Program()
    # RAM byte lanes and signed load test.
    p.li(1,0x20000000); p.li(2,0x12345678);p.emit(st(2,1,0))
    p.li(3,0x80);p.emit(st(3,1,1,0),it(4,1,1,0,3),it(5,1,1,4,3))
    p.li(6,0xffffff80);p.branch(4,6,"fail",1);p.branch(5,3,"fail",1)
    p.emit(it(7,1,0,2,3));p.li(6,0x12348078);p.branch(7,6,"fail",1)
    # GPIO output, and known input 0xa5 in testbench.
    p.li(8,0x40000000);p.li(9,0x11223344);p.emit(st(9,8,0),it(10,8,4,2,3))
    p.li(11,0xa5);p.branch(10,11,"fail",1)
    # Timer enable, compare/poll, W1C, stop.
    p.li(12,0x40002000);p.li(13,24);p.emit(st(13,12,4),it(13,0,1),st(13,12,8))
    p.label("timer_wait");p.emit(it(14,12,12,2,3));p.branch(14,0,"timer_wait")
    p.emit(st(13,12,12),st(0,12,8),it(14,12,12,2,3));p.branch(14,0,"fail",1)
    # UART TX polling, final byte is drained before EBREAK.
    p.li(15,0x40001000)
    for i,c in enumerate(b"NILE\n"):
        p.label("wait"+str(i));p.emit(it(16,15,4,2,3));p.branch(16,0,"wait"+str(i))
        p.emit(it(17,0,c),st(17,15,0,0))
    p.label("drain");p.emit(it(16,15,4,2,3));p.branch(16,0,"drain")
    # Unmapped access sets sticky fault; W1C; test final signature.
    p.li(18,0x50000000);p.emit(it(19,18,0,2,3));p.branch(19,0,"fail",1)
    p.li(20,0x40003000);p.emit(it(21,20,4,2,3));p.branch(21,0,"fail")
    p.emit(it(22,0,1),st(22,20,4),it(21,20,4,2,3));p.branch(21,0,"fail",1)
    p.li(23,0x4e494c45);p.emit(st(23,20,0),0x00100073)
    p.label("fail");p.li(20,0x40003000);p.li(23,0xbad);p.emit(st(23,20,0),0x00100073)
    return p.build()
def write(name,words):
    if len(words)>1024:raise ValueError("ROM capacity")
    BASE.mkdir(exist_ok=True)
    (BASE/name).write_text("".join(f"{w:08x}\n" for w in words+[0x00100073]*(1024-len(words))))
if __name__=="__main__":
    write("demo.hex",demo())
    write("fault.hex",[it(1,0,1),it(2,1,0,2,3)])
