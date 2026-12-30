"""Render selected signals from the actual Icarus-produced VCD as SVG."""
from pathlib import Path
from html import escape
import sys
def read_vcd(path):
    ids={}; events={}; time=0
    for line in Path(path).read_text().splitlines():
        t=line.split()
        if not t:continue
        if t[0]=="$var":ids[t[3]]=t[4];events[t[4]]=[]
        elif line.startswith("#"):time=int(line[1:])
        elif line[0] in "01xz" and line[1:] in ids:
            events[ids[line[1:]]].append((time,line[0]))
        elif line.startswith("b") and len(t)==2 and t[1] in ids:
            events[ids[t[1]]].append((time,t[0][1:]))
    return events,time
def render(path,out):
    e,end=read_vcd(path); names=[("rst_n","Reset released"),("tx","UART serial TX"),("pending_q","Timer pending"),("dv","Data valid"),("halt","CPU halted"),("bf","Bus fault")]
    w,h=1200,460;left,right=200,1150
    def x(t):return left+(right-left)*t/end
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">','<rect width="1200" height="460" fill="#f8fbfd" rx="16"/>','<rect width="1200" height="85" fill="#0b2639" rx="16"/>','<text x="30" y="36" fill="#fff" font-family="Arial" font-size="23" font-weight="bold">NileForge-RV · Native Icarus demo waveform</text>','<text x="30" y="62" fill="#c6d9e3" font-family="Arial" font-size="14">Actual VCD trace, times in microseconds · 904 processor cycles to EBREAK</text>']
    for n in range(10):
        t=n*1_000_000
        if t>end:break
        at=x(t);svg.append(f'<path d="M{at:.2f} 105V410" stroke="#d8e4ea"/><text x="{at:.2f}" y="435" text-anchor="middle" font-size="12" fill="#48667b" font-family="Arial">{n} µs</text>')
    for i,(signal,label) in enumerate(names):
        y=129+i*48
        svg.append(f'<text x="30" y="{y+4}" font-size="14" font-family="Arial" fill="#23465c">{escape(label)}</text>')
        vals=e[signal];prev=0;level="x";d=[]
        def yy(level):return y-12 if level=="1" else y+12 if level=="0" else y
        for t,v in vals:
            d.append(f"M{x(prev):.2f} {yy(level)} H{x(t):.2f} V{yy(v)}")
            prev=t;level=v
        d.append(f"M{x(prev):.2f} {yy(level)} H{right}")
        svg.append(f'<path d="{" ".join(d)}" stroke="#087e8b" stroke-width="1.6" fill="none"/>')
    svg.append('</svg>');Path(out).write_text("".join(svg))
if __name__=="__main__":
    render(sys.argv[1],sys.argv[2])
