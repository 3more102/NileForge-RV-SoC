"""Independent instruction-level model of the NileForge educational MCU."""
from pathlib import Path
MASK = 0xffffffff
RAM, GPIO, UART, TIMER, SYS = 0x20000000, 0x40000000, 0x40001000, 0x40002000, 0x40003000
def sx(v, n):
    v &= (1 << n) - 1
    return v - (1 << n) if v & (1 << (n-1)) else v
def signed(v): return sx(v,32)
class Soc:
    def __init__(self, words, gpio=0, uart_clks=16):
        if len(words)>1024 or uart_clks<1: raise ValueError("ROM size / UART divider")
        self.rom=list(words); self.ram=bytearray(4096); self.x=[0]*32
        self.pc=0; self.cycles=0; self.halt=0; self.gpio=0; self.gpio_in=gpio&MASK
        self.gpio1=self.gpio2=0; self.signature=0; self.fault=False
        self.count=0; self.compare=MASK; self.enable=False; self.pending=False
        self.uart=[]; self.uart_busy=0; self.uart_clks=uart_clks
    def read_word(self, address):
        a=address & ~3
        if RAM<=a<RAM+4096:
            i=a-RAM; return int.from_bytes(self.ram[i:i+4],"little")
        if a==GPIO:return self.gpio
        if a==GPIO+4:return self.gpio2
        if a==UART:return 0
        if a==UART+4:return int(self.uart_busy==0)
        if a==TIMER:return self.count
        if a==TIMER+4:return self.compare
        if a==TIMER+8:return int(self.enable)
        if a==TIMER+12:return int(self.pending)
        if a==SYS:return self.signature
        if a==SYS+4:return int(self.fault)
        self.fault=True;return 0
    def tick(self, store=None):
        # Peripheral updates match the bus edge: writes override counter tick;
        # serial status is sampled before this edge.
        old_count=self.count; was_busy=self.uart_busy
        self.cycles+=1;self.gpio2,self.gpio1=self.gpio1,self.gpio_in
        if was_busy:self.uart_busy-=1
        if self.enable:
            self.count=(self.count+1)&MASK
            if self.count==self.compare:self.pending=True
        if store is None:return
        address,size,value=store; a=address&~3; lane=address&3
        mask=((1<<(size*8))-1)<<(lane*8)
        w=(value<<(lane*8))&mask
        def merge(old):return (old&~mask)|w
        if RAM<=a<RAM+4096:
            self.ram[address-RAM:address-RAM+size]=(value&((1<<(8*size))-1)).to_bytes(size,"little")
        elif a==GPIO:self.gpio=merge(self.gpio)
        elif a==UART:
            if lane==0 and not was_busy:
                self.uart.append(value&255);self.uart_busy=10*self.uart_clks
        elif a==TIMER:self.count=merge(old_count)
        elif a==TIMER+4:self.compare=merge(self.compare)
        elif a==TIMER+8:
            if lane==0:self.enable=bool(value&1)
        elif a==TIMER+12:
            if lane==0 and value&1:self.pending=False
        elif a==SYS:self.signature=merge(self.signature)
        elif a==SYS+4:
            if lane==0 and value&1:self.fault=False
        else:self.fault=True
    def step(self):
        if self.halt:return
        inst=self.rom[self.pc//4] if self.pc<4*len(self.rom) and self.pc%4==0 else 0x00100073
        op=inst&127; rd=(inst>>7)&31; f=(inst>>12)&7
        a=self.x[(inst>>15)&31]; breg=(inst>>20)&31; b=self.x[breg]
        f7=inst>>25; imm=sx(inst>>20,12); nxt=(self.pc+4)&MASK
        result=None; store=None
        if op==0x37:result=inst&0xfffff000
        elif op==0x17:result=self.pc+(inst&0xfffff000)
        elif op==0x6f:
            off=sx(((inst>>31)<<20)|(((inst>>12)&255)<<12)|(((inst>>20)&1)<<11)|(((inst>>21)&1023)<<1),21)
            result=nxt;nxt=(self.pc+off)&MASK
        elif op==0x67 and f==0:result=nxt;nxt=(a+imm)&0xfffffffe
        elif op==0x63 and f in (0,1,4,5,6,7):
            decision={0:a==b,1:a!=b,4:signed(a)<signed(b),5:signed(a)>=signed(b),6:a<b,7:a>=b}[f]
            off=sx(((inst>>31)<<12)|(((inst>>7)&1)<<11)|(((inst>>25)&63)<<5)|(((inst>>8)&15)<<1),13)
            if decision:nxt=(self.pc+off)&MASK
        elif op in (3,0x23):
            valid=(0,1,2,4,5) if op==3 else (0,1,2)
            if f not in valid:self.halt=3
            else:
                size=1<<(f&3); off=imm if op==3 else sx(((inst>>25)<<5)|((inst>>7)&31),12)
                addr=(a+off)&MASK
                if addr%size:self.halt=4
                elif op==0x23:store=(addr,size,b)
                else:
                    word=self.read_word(addr); val=(word>>(8*(addr&3)))&((1<<(8*size))-1)
                    result=sx(val,size*8) if f<4 else val
        elif op==0x13:
            if f==0:result=a+imm
            elif f==1 and f7==0:result=a<<breg
            elif f==2:result=int(signed(a)<imm)
            elif f==3:result=int(a<(imm&MASK))
            elif f==4:result=a^(imm&MASK)
            elif f==5 and f7 in (0,32):result=(signed(a) if f7==32 else a)>>breg
            elif f==6:result=a|(imm&MASK)
            elif f==7:result=a&(imm&MASK)
            else:self.halt=3
        elif op==0x33:
            if f7==0:
                result={0:lambda:a+b,1:lambda:a<<(b&31),2:lambda:int(signed(a)<signed(b)),
                        3:lambda:int(a<b),4:lambda:a^b,5:lambda:a>>(b&31),6:lambda:a|b,7:lambda:a&b}[f]()
            elif f7==32 and f in (0,5):result=a-b if f==0 else signed(a)>>(b&31)
            else:self.halt=3
        elif op==0xf and f==0:pass
        elif inst==0x00100073:self.halt=1
        elif inst==0x00000073:self.halt=2
        else:self.halt=3
        if not self.halt and nxt%4:self.halt=5
        if not self.halt:
            if result is not None and rd:self.x[rd]=result&MASK
            self.pc=nxt
        self.tick(store if not self.halt else None)
    def run(self,max_cycles=100000):
        while not self.halt and self.cycles<max_cycles:self.step()
        if not self.halt:raise TimeoutError("CPU cycle budget exhausted")
        return self
    def snapshot(self):
        return {"pc":self.pc,"cycles":self.cycles,"halt_reason":self.halt,"gpio":self.gpio,
                "signature":self.signature,"bus_fault":self.fault,"uart":bytes(self.uart).decode("ascii","replace")}
def load_hex(path):
    lines=Path(path).read_text().splitlines()
    if any(len(x)!=8 or any(c not in "0123456789abcdefABCDEF" for c in x) for x in lines):
        raise ValueError("Expected one 32-bit hexadecimal word per line")
    return [int(x,16) for x in lines]
if __name__=="__main__":
    import argparse,json
    p=argparse.ArgumentParser();p.add_argument("rom");p.add_argument("--gpio",type=lambda x:int(x,0),default=0)
    a=p.parse_args();print(json.dumps(Soc(load_hex(a.rom),a.gpio).run().snapshot(),indent=2))
