#!/usr/bin/env python3
"""Unpack the Elite Legend 128K TR-DOS disk (third-party, work/legend_trd/, read only) into memory dumps for reading.

usage: python3 -I tools/legend_unpack.py DISK.trd OUTDIR      -> OUTDIR/mem48.bin (&4000-&BFFF), bank0.bin .. bank7.bin (16 KB each, as seen at &C000)

The disk boots a BASIC line that reads 8 sectors to &4000 (stage 1). Stage 1 reads ten blocks in turn from the sectors that follow (sector counts and 128K bank
values are in its code at &4000-&4085, the table below) into &6000 or &4800 and runs a packer's decompressor (stage 1 &432C: an LZ coder with Elias-gamma lengths and a
self-modified offset, the ZX0 family) into the target. This script does the same with a tiny interpreter for exactly the opcodes of that routine, so nothing
from the disk is executed beyond it. What it does not do: the later stages (hard-disk probe at &41CC, the game's own start at &793C) and TR-DOS itself.
Checked on the v1.09 English TRD (2026-12-01): all ten blocks decode, &793C is code, the market strings are plain text in bank 3.
"""
import sys
def run(mem, code, hl, de):
    # mem: a flat 64K image holding the unpacker (stage 1 at &4000), the source block at hl and the target at de
    r=dict(a=0,b=0,c=0,d=de>>8,e=de&255,h=hl>>8,l=hl&255,sp=0xFFF0); Z=0;C=0
    r['h'],r['l']=hl>>8,hl&255
    pc=0x432C; stack=[]
    def rd(a): return mem[a&0xFFFF]
    def HL(): return r['h']<<8|r['l']
    def BC(): return r['b']<<8|r['c']
    def DE(): return r['d']<<8|r['e']
    steps=0
    while True:
        steps+=1
        op=rd(pc); pc+=1
        if op==0x01: r['c']=rd(pc); r['b']=rd(pc+1); pc+=2
        elif op==0xED:
            o2=rd(pc); pc+=1
            if o2==0x43: a=rd(pc)|rd(pc+1)<<8; pc+=2; mem[a]=r['c']; mem[a+1]=r['b']
            elif o2==0xB0:
                n=BC() or 0x10000
                while n:
                    mem[DE()]=mem[HL()]
                    v=(HL()+1)&0xFFFF; r['h'],r['l']=v>>8,v&255
                    v=(DE()+1)&0xFFFF; r['d'],r['e']=v>>8,v&255
                    n-=1
                r['b']=r['c']=0
            else: raise Exception(f"ED {o2:02x} at {pc-2:04x}")
        elif op==0x03: v=(BC()+1)&0xFFFF; r['b'],r['c']=v>>8,v&255
        elif op==0x3E: r['a']=rd(pc); pc+=1
        elif op==0x0E: r['c']=rd(pc); pc+=1
        elif op==0x18: d=rd(pc); pc+=1; pc=(pc+(d-256 if d>127 else d))&0xFFFF
        elif op in (0x38,0x30,0x20,0x28):
            d=rd(pc); pc+=1
            t={0x38:C==1,0x30:C==0,0x20:Z==0,0x28:Z==1}[op]
            if t: pc=(pc+(d-256 if d>127 else d))&0xFFFF
        elif op==0x87:
            v=r['a']*2; C=v>>8; r['a']=v&255; Z=int(r['a']==0)
        elif op==0x17:
            v=r['a']*2+C; C=v>>8; r['a']=v&255
        elif op in (0xC2,0xCA,0xD2,0xDA):
            a=rd(pc)|rd(pc+1)<<8; pc+=2
            t={0xC2:Z==0,0xCA:Z==1,0xD2:C==0,0xDA:C==1}[op]
            if t: pc=a
        elif op==0xC3: pc=rd(pc)|rd(pc+1)<<8
        elif op==0x7E: r['a']=rd(HL())
        elif op==0x23: v=(HL()+1)&0xFFFF; r['h'],r['l']=v>>8,v&255
        elif op==0xD4:
            a=rd(pc)|rd(pc+1)<<8; pc+=2
            if C==0: stack.append(pc); pc=a
        elif op==0xCD:
            a=rd(pc)|rd(pc+1)<<8; pc+=2; stack.append(pc); pc=a
        elif op==0x0C: r['c']=(r['c']+1)&255; Z=int(r['c']==0)
        elif op==0xC8:
            if Z==1:
                if not stack: return steps
                pc=stack.pop()
        elif op==0xC0:
            if Z==0:
                if not stack: return steps
                pc=stack.pop()
        elif op==0xD8:
            if C==1:
                if not stack: return steps
                pc=stack.pop()
        elif op==0xC9:
            if not stack: return steps
            pc=stack.pop()
        elif op==0x41: r['b']=r['c']
        elif op==0x4E: r['c']=rd(HL())
        elif op==0xCB:
            o2=rd(pc); pc+=1
            reg={0x18:'b',0x19:'c',0x10:'b',0x11:'c'}[o2]
            v=r[reg]
            if o2 in (0x18,0x19): nc=v&1; v=(v>>1)|(C<<7)
            else: nc=v>>7; v=((v<<1)&255)|C
            r[reg]=v; C=nc; Z=int(v==0)
        elif op==0xE5: stack.append(('hl',HL()))
        elif op==0xE1:
            t,v=stack.pop(); r['h'],r['l']=v>>8,v&255
        elif op==0x21: v=rd(pc)|rd(pc+1)<<8; pc+=2; r['h'],r['l']=v>>8,v&255
        elif op==0x19:
            v=HL()+DE(); C=v>>16; v&=0xFFFF; r['h'],r['l']=v>>8,v&255
        else: raise Exception(f"op {op:02x} at {pc-1:04x}")


# ---- the disk walk
d=open(sys.argv[1],"rb").read()
base=16*256            # track 1 sector 0 = the BASIC sector
pos=base+9*256         # stage 1 took sectors 1-8
mem=bytearray(65536)
stage=d[base+256:base+256+2048]; mem[0x4000:0x4800]=stage
banks={i:bytearray(16384) for i in range(8)}
# (hl, de, b, a)
blocks=[(0x6000,0xC000,0x0A,0x17),(0x6000,0xC000,0x28,0x18),(0x6000,0xC000,0x23,0x19),(0x6000,0xC800,0x26,0x1B),
        (0x6000,0xC000,0x28,0x1C),(0x6000,0xCE00,0x27,0x1E),(0x6000,0xDB00,0x18,0x1F),
        (0x9700,0x8000,0x28,0x1F),(0x4800,0xB981,0x04,0x1F),(0x4800,0x6000,0x0D,0x1F)]
for n,(hl,de,b,a) in enumerate(blocks):
    src=d[pos:pos+b*256]; pos+=b*256
    mem[hl:hl+len(src)]=src
    bk=a&7; mem[0xC000:0x10000]=banks[bk]
    before=bytes(mem)
    steps=run(mem,None,hl,de)
    banks[bk][:]=mem[0xC000:0x10000]
    print(f"block {n}: src {hl:#06x} {b} sectors, dest {de:#06x} bank {bk}, steps {steps}, disk pos now {(pos-base)//256} sectors")
mem[0xC000:0x10000]=banks[7]
out=sys.argv[2]
import os; os.makedirs(out,exist_ok=True)
open(out+"/mem48.bin","wb").write(bytes(mem[0x4000:0xC000]))
for i in range(8): open(f"{out}/bank{i}.bin","wb").write(bytes(banks[i]))
print("entry 793C bytes:",mem[0x793C:0x7950].hex(" "))
