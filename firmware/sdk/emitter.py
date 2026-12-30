"""Small validated RV32I machine-code emitter, no cross compiler dependency."""
def check(v,bits):
    if not -(1<<(bits-1))<=v<(1<<(bits-1)):raise ValueError(f"signed {bits}-bit immediate: {v}")
    return v&((1<<bits)-1)
def reg(v):
    if not 0<=v<32:raise ValueError("register out of range")
    return v
def it(rd,rs,imm,f=0,op=0x13):
    return check(imm,12)<<20|reg(rs)<<15|f<<12|reg(rd)<<7|op
def st(rs,base,off,f=2):
    x=check(off,12);return (x>>5)<<25|reg(rs)<<20|reg(base)<<15|f<<12|(x&31)<<7|0x23
def br(a,b,off,f=0):
    if off%2:raise ValueError("unaligned branch")
    x=check(off,13);return ((x>>12)&1)<<31|((x>>5)&63)<<25|reg(b)<<20|reg(a)<<15|f<<12|((x>>1)&15)<<8|((x>>11)&1)<<7|0x63
def lui(rd,upper):
    if not 0<=upper<1<<20:raise ValueError("upper immediate")
    return upper<<12|reg(rd)<<7|0x37
def rr(rd,a,b,f=0,f7=0):
    return f7<<25|reg(b)<<20|reg(a)<<15|f<<12|reg(rd)<<7|0x33
class Program:
    def __init__(self):self.words=[];self.labels={};self.fixups=[]
    def emit(self,*words):self.words.extend(words)
    def label(self,name):
        if name in self.labels:raise ValueError("duplicate label")
        self.labels[name]=len(self.words)*4
    def branch(self,a,b,name,f=0):
        self.fixups.append((len(self.words),a,b,name,f));self.emit(0)
    def li(self,rd,v):
        v &= 0xffffffff; hi=((v+0x800)>>12)&0xfffff; lo=(v&0xfff)
        if lo>=2048:lo-=4096
        self.emit(lui(rd,hi),it(rd,rd,lo))
    def build(self):
        out=self.words[:]
        for idx,a,b,name,f in self.fixups:out[idx]=br(a,b,self.labels[name]-idx*4,f)
        return out
