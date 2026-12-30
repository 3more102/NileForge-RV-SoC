"""Run real RTL differential checks against independent instruction model."""
import argparse, json, os, random, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from firmware.sdk.emitter import Program, rr, it, st
from model.soc import Soc, RAM

def program(seed):
    rng=random.Random(seed);p=Program();p.li(31,RAM);p.li(30,0x40000000);p.li(29,0x40003000)
    for rd in range(1,15):p.li(rd,rng.getrandbits(32))
    for i in range(80):
        rd,a,b=[rng.randrange(0,29) for _ in range(3)]
        choice=rng.randrange(7)
        if choice==0:p.emit(rr(rd,a,b,rng.randrange(8)))
        elif choice==1:p.emit(rr(rd,a,b,rng.choice((0,5)),32))
        elif choice==2:p.emit(it(rd,a,rng.randrange(-2048,2048),rng.choice((0,2,3,4,6,7))))
        elif choice==3:p.emit(it(rd,a,rng.randrange(32),rng.choice((1,5))))
        elif choice==4:
            f=rng.randrange(3);size=1<<f;off=rng.randrange(64//size)*size
            p.emit(st(a,31,off,f),it(rd,31,off,f,3))
        elif choice==5:
            f=rng.choice((4,5));size=1<<(f&3);off=rng.randrange(64//size)*size
            p.emit(it(rd,31,off,f,3))
        else:
            label=f"skip{i}";p.branch(a,b,label,rng.choice((0,1,4,5,6,7)))
            p.emit(it(rd,rng.randrange(29),rng.randrange(-2048,2048)));p.label(label)
    p.emit(st(4,30,0),st(5,29,0),0x00100073)
    return p.build()

def compare(exe,words,path):
    path.write_text("".join(f"{w:08x}\n" for w in words+[0x00100073]*(1024-len(words))))
    m=Soc(words,gpio=0xa5).run()
    vvp=os.environ.get("VVP","vvp")
    result=subprocess.check_output([vvp,str(exe),f"+IMAGE={path}"],text=True,timeout=10)
    state=None;regs={};ram={}
    for line in result.splitlines():
        t=line.split()
        if t and t[0]=="STATE":state=[int(t[1],16),int(t[2]),int(t[3]),int(t[4],16),int(t[5],16),int(t[6])]
        elif t and t[0]=="REG":regs[int(t[1])]=int(t[2],16)
        elif t and t[0]=="RAM":ram[int(t[1])]=int(t[2],16)
    expected=[m.pc,m.cycles,m.halt,m.gpio,m.signature,int(m.fault)]
    assert state==expected,(state,expected)
    assert len(regs)==32 and len(ram)==16,"missing RTL observations"
    assert [regs[i] for i in range(32)]==m.x,[(i,regs[i],m.x[i])for i in range(32)if regs[i]!=m.x[i]]
    expected_ram=[int.from_bytes(m.ram[i*4:i*4+4],"little") for i in range(16)]
    assert [ram[i] for i in range(16)]==expected_ram
    return {"cycles":m.cycles,"instructions":len(words),"state":state,"compared_values":54}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--count",type=int,default=48);p.add_argument("--seed",type=int,default=20261230)
    a=p.parse_args();d=Path("build");d.mkdir(exist_ok=True);exe=d/"tb_differential.vvp"
    rtl=["rtl/core/rv32_core.sv","rtl/peripherals/nf_timer.sv","rtl/peripherals/nf_uart_tx.sv","rtl/nileforge_soc.sv","tb/tb_differential.sv"]
    subprocess.run([os.environ.get("IVERILOG","iverilog"),"-g2012","-s","tb_differential","-o",str(exe),*rtl],check=True)
    runs=[]
    for i in range(a.count):
        r=compare(exe,program(a.seed+i),d/"diff.hex");r["seed"]=a.seed+i;runs.append(r)
    # explicit directed fault/halt opcodes
    for w in ([0xffffffff],[0x00000073],[0x002000ef],[it(1,0,1),it(2,1,0,2,3)]):
        r=compare(exe,w,d/"diff.hex");r["seed"]="directed";runs.append(r)
    summary={"programs":len(runs),"cycles":sum(r["cycles"]for r in runs),"state_values":sum(r["compared_values"]for r in runs),"runs":runs}
    (d/"differential.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"PASS {summary['programs']} real RTL/model programs, {summary['cycles']} cycles, {summary['state_values']} state values")
