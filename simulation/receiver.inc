* One discrete receiver channel. All values correspond to the KiCad sheet.
* BUS low -> OUT high. Positive feedback goes to the reference-side base.
* VA powers the transistor stage; VCC powers the 3.3 V logic gate.
.subckt LTP_RECEIVER BUS OUT VA VCC VREF GND
+ params: RIN=100 RREF=100 RFB=6.8k RCOL=680 RTAIL=180 RPULL=1k
+ CPAR=2p CBASE=1p CLOAD=15p VOS=0
RIN BUS BSOURCE {RIN}
* Zero-valued source in nominal runs; VOS introduces pair mismatch sensitivity.
VOS BSOURCE BINPUT {VOS}
QBUS VA BINPUT TAIL NPN_BUS
QREF COLLECTOR BREF TAIL NPN_REF
RTAIL TAIL GND {RTAIL}
RCOL VA COLLECTOR {RCOL}
RREF VREF BREF {RREF}
RFB OUT BREF {RFB}
DCLAMP BREF COLLECTOR BAT54
QFOLLOW VA COLLECTOR LOGIC_IN NPN_GENERIC
RPULL LOGIC_IN GND {RPULL}
XBUFFER OUT LOGIC_IN VCC GND SN74LVC04A
* Assumed layout parasitics and external load, NOT fitted capacitors.
CPAR COLLECTOR GND {CPAR}
CBASE BREF GND {CBASE}
CLOAD OUT GND {CLOAD}
.ends LTP_RECEIVER
