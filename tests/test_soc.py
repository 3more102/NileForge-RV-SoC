import random
import tempfile
import unittest
from pathlib import Path

from model.soc import Soc,load_hex,RAM,GPIO,UART,TIMER,SYS,MASK
from firmware.sdk.emitter import Program,it,st,rr,br
from tools.bin_to_hex import convert
from firmware.examples.build_images import demo

def signed(x):return x if x<0x80000000 else x-0x100000000
class FirmwareTests(unittest.TestCase):
    def test_demo(self):
        m=Soc(load_hex("firmware/images/demo.hex"),gpio=0xa5).run()
        self.assertEqual(m.snapshot(),{"pc":316,"cycles":904,"halt_reason":1,
          "gpio":0x11223344,"signature":0x4e494c45,"bus_fault":False,"uart":"NILE\n"})
        self.assertEqual(int.from_bytes(m.ram[:4],"little"),0x12348078)
        self.assertFalse(m.pending or m.enable)
    def test_deterministic_rom(self):
        self.assertEqual(load_hex("firmware/images/demo.hex")[:len(demo())],demo())
        self.assertEqual(len(load_hex("firmware/images/demo.hex")),1024)
    def test_fault(self):
        m=Soc(load_hex("firmware/images/fault.hex")).run()
        self.assertEqual((m.halt,m.pc,m.x[2],m.fault),(4,4,0,False))

class ArchitectureTests(unittest.TestCase):
    def test_register_alu_random(self):
        rng=random.Random(20261230)
        for _ in range(300):
            a,b=rng.getrandbits(32),rng.getrandbits(32)
            expected=[a+b,a<<(b&31),int(signed(a)<signed(b)),int(a<b),a^b,a>>(b&31),a|b,a&b]
            p=Program();p.li(1,a);p.li(2,b)
            p.emit(*(rr(3+i,1,2,i) for i in range(8)),rr(11,1,2,0,32),rr(12,1,2,5,32),it(0,1,7),0x00100073)
            m=Soc(p.build()).run()
            self.assertEqual(m.x[3:13],[x&MASK for x in expected+[a-b,signed(a)>>(b&31)]])
            self.assertEqual(m.x[0],0)
    def test_immediate_alu_random(self):
        rng=random.Random(12)
        for _ in range(200):
            a=rng.getrandbits(32);b=rng.randrange(-2048,2048)
            p=Program();p.li(1,a)
            for i,f in enumerate((0,2,3,4,6,7)):p.emit(it(2+i,1,b,f))
            p.emit(0x00100073)
            m=Soc(p.build()).run();want=[a+b,int(signed(a)<b),int(a<(b&MASK)),a^(b&MASK),a|(b&MASK),a&(b&MASK)]
            self.assertEqual(m.x[2:8],[v&MASK for v in want])
    def test_branch_matrix(self):
        values=[0,1,0x7fffffff,0x80000000,0xffffffff]
        for a in values:
            for b in values:
                for f,taken in [(0,a==b),(1,a!=b),(4,signed(a)<signed(b)),(5,signed(a)>=signed(b)),(6,a<b),(7,a>=b)]:
                    p=Program();p.li(1,a);p.li(2,b);p.branch(1,2,"end",f)
                    p.emit(it(3,0,5));p.label("end");p.emit(0x00100073)
                    self.assertEqual(Soc(p.build()).run().x[3],0 if taken else 5)
    def test_jump_and_link(self):
        # jal x1,+8, skip instruction; jalr x4,x1,+12 => PC=16, link=12.
        p=[0x008000ef,it(2,0,99),it(4,1,12,0,0x67),it(2,0,98),it(2,0,7),0x00100073]
        m=Soc(p).run();self.assertEqual((m.x[1],m.x[4],m.x[2]),(4,12,7))
    def test_memory_random_byte_halfword_word(self):
        rng=random.Random(42)
        for _ in range(200):
            original=rng.getrandbits(32); replacement=rng.getrandbits(32)
            size=rng.choice((1,2,4));lane=rng.choice(list(range(0,4,size)))
            f={1:0,2:1,4:2}[size]
            p=Program();p.li(1,RAM);p.li(2,original);p.li(3,replacement)
            p.emit(st(2,1,0),st(3,1,lane,f),it(4,1,0,2,3),it(5,1,lane,f,3))
            if size<4:p.emit(it(6,1,lane,f+4,3))
            p.emit(0x00100073)
            m=Soc(p.build()).run();expected=bytearray(original.to_bytes(4,"little"))
            expected[lane:lane+size]=replacement.to_bytes(4,"little")[:size]
            self.assertEqual(m.ram[:4],expected);self.assertEqual(m.x[4],int.from_bytes(expected,"little"))
            self.assertEqual(m.x[5],int.from_bytes(expected[lane:lane+size],"little",signed=True)&MASK)
            if size<4:self.assertEqual(m.x[6],int.from_bytes(expected[lane:lane+size],"little"))
    def test_halt_reason_and_no_commit(self):
        for word,code in [(0xffffffff,3),(0x00000073,2),(0x00100073,1),(0x002000ef,5),(0x40109113,3)]:
            m=Soc([word]).run();self.assertEqual(m.halt,code)
            self.assertEqual(m.pc,0);self.assertEqual(m.x,[0]*32)
    def test_bounds(self):
        with self.assertRaises(TimeoutError):Soc([0x0000006f]).run(20)
        self.assertEqual(Soc([0x00100073]).run().cycles,1)
        self.assertEqual(Soc([]).run().halt,1)

class PeripheralTests(unittest.TestCase):
    def test_byte_strobes_and_no_alias(self):
        m=Soc([]);m.tick((GPIO,4,0x12345678));m.tick((GPIO+2,1,0xff))
        self.assertEqual(m.gpio,0x12ff5678)
        m.tick((GPIO+4,4,0));self.assertTrue(m.fault)
        m.tick((SYS+4,1,1));self.assertFalse(m.fault)
        m.tick((RAM+4092,4,0xfeedbeef))
        self.assertEqual(m.read_word(RAM+4092),0xfeedbeef)
        self.assertEqual(m.read_word(RAM+4096),0);self.assertTrue(m.fault)
    def test_uart_busy_write(self):
        m=Soc([],uart_clks=3);m.tick((UART,1,65))
        self.assertEqual(m.read_word(UART+4),0)
        m.tick((UART,1,66))
        for _ in range(29):m.tick()
        self.assertEqual(m.read_word(UART+4),1)
        m.tick((UART,1,67));self.assertEqual(bytes(m.uart),b"AC")
    def test_timer_wrap_and_sticky(self):
        m=Soc([]);m.tick((TIMER,4,MASK));m.tick((TIMER+4,4,0));m.tick((TIMER+8,4,1));m.tick()
        self.assertEqual(m.count,0);self.assertTrue(m.pending)
        m.tick();self.assertTrue(m.pending);m.tick((TIMER+12,1,1));self.assertFalse(m.pending)
        m.tick((TIMER+8,4,0));c=m.count;m.tick();self.assertEqual(m.count,c)
    def test_gpio_synchronization(self):
        m=Soc([],gpio=0x1234);self.assertEqual(m.read_word(GPIO+4),0);m.tick();self.assertEqual(m.read_word(GPIO+4),0);m.tick();self.assertEqual(m.read_word(GPIO+4),0x1234)

class ToolTests(unittest.TestCase):
    def test_converter(self):
        words=convert(bytes.fromhex("1300000073001000")).splitlines()
        self.assertEqual(words[:2],["00000013","00100073"]);self.assertEqual(len(words),1024)
        for data in (b"x",bytes(4100)):
            with self.assertRaises(ValueError):convert(data)
    def test_encoder_validation(self):
        for args in ((32,0,0),(1,32,0),(1,0,2048),(1,0,-2049)):
            with self.assertRaises(ValueError):it(*args)
        with self.assertRaises(ValueError):br(1,2,3)
        p=Program();p.label("a")
        with self.assertRaises(ValueError):p.label("a")
    def test_hex_reject(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"x.hex"
            for bad in ("123","zzzzzzzz","000000001"):
                f.write_text(bad)
                with self.assertRaises(ValueError):load_hex(f)
