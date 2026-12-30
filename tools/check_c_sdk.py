"""Validate compiled C firmware on native RTL and independent interpreter."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model.soc import Soc, load_hex

def require(condition, message):
    if not condition:raise AssertionError(message)

def check(simulator, executable, rom, log, output):
    model=Soc(load_hex(rom),gpio=0xa5).run(max_cycles=4000)
    expected=[model.pc, model.cycles, model.halt, model.gpio, model.signature, int(model.fault)]
    require(model.halt==1 and model.signature==0x4e494c45 and model.gpio==0x11223344 and not model.fault,
            "C firmware model state does not satisfy expected result")
    require(bytes(model.uart)==b"NILE\n" and model.x[2]==0x20001000 and not model.enable and not model.pending,
            "C firmware model UART/stack/timer result differs")
    run=subprocess.run([simulator,executable,"+VCD"],capture_output=True,text=True,timeout=20)
    Path(log).write_text(run.stdout+run.stderr)
    require(run.returncode==0,"Native RTL execution failed (see log)")
    state=None;regs={};ram={};uart={}
    for line in run.stdout.splitlines():
        t=line.split()
        if not t:continue
        if t[0]=="STATE":
            require(state is None,"duplicate STATE")
            state=[int(t[1],16),int(t[2]),int(t[3]),int(t[4],16),int(t[5],16),int(t[6])]
        elif t[0] in ("REG","RAM","UART"):
            dst={"REG":regs,"RAM":ram,"UART":uart}[t[0]];index=int(t[1])
            require(index not in dst,"duplicate observation")
            dst[index]=int(t[2],16)
    require(state==expected,f"state mismatch: RTL={state}, model={expected}")
    require(set(regs)==set(range(32)) and set(ram)==set(range(1024)) and set(uart)==set(range(5)),
            "incomplete observation set")
    require([regs[i] for i in range(32)]==model.x,"register mismatch")
    require([ram[i] for i in range(1024)]==[int.from_bytes(model.ram[4*i:4*i+4],"little") for i in range(1024)],"SRAM mismatch")
    require(bytes(uart[i] for i in range(5))==bytes(model.uart),"serialized UART mismatch")
    summary={"state":model.snapshot(),"compared_values":6+32+1024+5,
             "sram_bytes":4096,"stack_pointer":regs[2],"serial_bytes":5,"verified":"native RTL and independent model"}
    Path(output).write_text(json.dumps(summary,indent=2)+"\n")
    print(f"PASS compiled C SDK: {model.cycles} cycles, {summary['compared_values']} RTL/model values, full SRAM and UART")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--vvp",default="vvp")
    p.add_argument("--exe",default="build/tb_c_sdk.vvp");p.add_argument("--rom",default="build/hello.hex")
    p.add_argument("--log",default="build/c_sdk.log");p.add_argument("--json",default="build/c_sdk.json")
    a=p.parse_args();check(a.vvp,a.exe,a.rom,a.log,a.json)
