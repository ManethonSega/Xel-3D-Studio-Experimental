package main
import "C"
import ("math"; "unsafe")
func main() {}

//export e1_motion
func e1_motion(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/6; i++ {
        d := src[i*6+0]
        a := src[i*6+1]
        b := src[i*6+2]
        c := src[i*6+3]
        co := src[i*6+4]
        si := src[i*6+5]
        x := (a * co)
        y := (a * si)
        u := (d - x)
        v := (-y)
        w := math.Sqrt(((u * u) + (v * v)))
        pr := ((((b * b) - (c * c)) + (w * w)) / (2.0 * w))
        ht := math.Sqrt(math.Max(0.0,((b * b) - (pr * pr))))
        tx := (x + (((u * pr) - (v * ht)) / w))
        ty := (y + (((v * pr) + (u * ht)) / w))
        dst[i*5+0] = d
        dst[i*5+1] = x
        dst[i*5+2] = y
        dst[i*5+3] = tx
        dst[i*5+4] = ty
    }
}

//export e1_clearance
func e1_clearance(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/5; i++ {
        d := src[i*5+0]
        x := src[i*5+1]
        y := src[i*5+2]
        tx := src[i*5+3]
        ty := src[i*5+4]
        vx0 := (x - 0.0)
        vy0 := (y - 0.0)
        ll0 := ((vx0 * vx0) + (vy0 * vy0))
        ex1 := (d - 0.0)
        ey1 := (0.0 - 0.0)
        t1 := math.Min(1.0,math.Max(0.0,(((ex1 * vx0) + (ey1 * vy0)) / ll0)))
        ax1 := (ex1 - (t1 * vx0))
        ay1 := (ey1 - (t1 * vy0))
        sq1 := ((ax1 * ax1) + (ay1 * ay1))
        ex3 := (tx - 0.0)
        ey3 := (ty - 0.0)
        t3 := math.Min(1.0,math.Max(0.0,(((ex3 * vx0) + (ey3 * vy0)) / ll0)))
        ax3 := (ex3 - (t3 * vx0))
        ay3 := (ey3 - (t3 * vy0))
        sq3 := ((ax3 * ax3) + (ay3 * ay3))
        vx1 := (tx - x)
        vy1 := (ty - y)
        ll1 := ((vx1 * vx1) + (vy1 * vy1))
        ex4 := (0.0 - x)
        ey4 := (0.0 - y)
        t4 := math.Min(1.0,math.Max(0.0,(((ex4 * vx1) + (ey4 * vy1)) / ll1)))
        ax4 := (ex4 - (t4 * vx1))
        ay4 := (ey4 - (t4 * vy1))
        sq4 := ((ax4 * ax4) + (ay4 * ay4))
        ex5 := (d - x)
        ey5 := (0.0 - y)
        t5 := math.Min(1.0,math.Max(0.0,(((ex5 * vx1) + (ey5 * vy1)) / ll1)))
        ax5 := (ex5 - (t5 * vx1))
        ay5 := (ey5 - (t5 * vy1))
        sq5 := ((ax5 * ax5) + (ay5 * ay5))
        vx2 := (tx - d)
        vy2 := (ty - 0.0)
        ll2 := ((vx2 * vx2) + (vy2 * vy2))
        ex8 := (0.0 - d)
        ey8 := (0.0 - 0.0)
        t8 := math.Min(1.0,math.Max(0.0,(((ex8 * vx2) + (ey8 * vy2)) / ll2)))
        ax8 := (ex8 - (t8 * vx2))
        ay8 := (ey8 - (t8 * vy2))
        sq8 := ((ax8 * ax8) + (ay8 * ay8))
        ex10 := (x - d)
        ey10 := (y - 0.0)
        t10 := math.Min(1.0,math.Max(0.0,(((ex10 * vx2) + (ey10 * vy2)) / ll2)))
        ax10 := (ex10 - (t10 * vx2))
        ay10 := (ey10 - (t10 * vy2))
        sq10 := ((ax10 * ax10) + (ay10 * ay10))
        gap := math.Sqrt(math.Min(math.Min(math.Min(math.Min(math.Min(math.Min(math.Min(math.Min(ll0,sq1),sq3),ll1),sq4),sq5),ll2),sq8),sq10))
        dst[i*1+0] = gap
    }
}

//export e1_geometry
func e1_geometry(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/3; i++ {
        a := src[i*3+0]
        width := src[i*3+1]
        depth := src[i*3+2]
        x0 := ((-width) / 2.0)
        x1 := (a + (width / 2.0))
        y0 := ((-width) / 2.0)
        y1 := (width / 2.0)
        z0 := 0.0
        vol := (((x1 - x0) * width) * depth)
        dst[i*25+0] = x0
        dst[i*25+1] = y0
        dst[i*25+2] = z0
        dst[i*25+3] = x1
        dst[i*25+4] = y0
        dst[i*25+5] = z0
        dst[i*25+6] = x1
        dst[i*25+7] = y1
        dst[i*25+8] = z0
        dst[i*25+9] = x0
        dst[i*25+10] = y1
        dst[i*25+11] = z0
        dst[i*25+12] = x0
        dst[i*25+13] = y0
        dst[i*25+14] = depth
        dst[i*25+15] = x1
        dst[i*25+16] = y0
        dst[i*25+17] = depth
        dst[i*25+18] = x1
        dst[i*25+19] = y1
        dst[i*25+20] = depth
        dst[i*25+21] = x0
        dst[i*25+22] = y1
        dst[i*25+23] = depth
        dst[i*25+24] = vol
    }
}

//export e1_beam
func e1_beam(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/5; i++ {
        a := src[i*5+0]
        width := src[i*5+1]
        depth := src[i*5+2]
        force := src[i*5+3]
        modulus := src[i*5+4]
        inertia := ((((depth * width) * width) * width) / 12.0)
        bend := (force / (modulus * inertia))
        dy := (bend * (((((a * a) * a) / 3.0) + ((5.0 * a) * a)) + (25.0 * a)))
        strain := (((bend * (a + 5.0)) * width) / 2.0)
        dst[i*2+0] = dy
        dst[i*2+1] = strain
    }
}

//export e1_frustum
func e1_frustum(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/34; i++ {
        r0 := src[i*34+0]
        z0 := src[i*34+1]
        r1 := src[i*34+2]
        z1 := src[i*34+3]
        r2 := src[i*34+4]
        z2 := src[i*34+5]
        r3 := src[i*34+6]
        z3 := src[i*34+7]
        r4 := src[i*34+8]
        z4 := src[i*34+9]
        r5 := src[i*34+10]
        z5 := src[i*34+11]
        r6 := src[i*34+12]
        z6 := src[i*34+13]
        r7 := src[i*34+14]
        z7 := src[i*34+15]
        r8 := src[i*34+16]
        z8 := src[i*34+17]
        r9 := src[i*34+18]
        z9 := src[i*34+19]
        r10 := src[i*34+20]
        z10 := src[i*34+21]
        r11 := src[i*34+22]
        z11 := src[i*34+23]
        r12 := src[i*34+24]
        z12 := src[i*34+25]
        r13 := src[i*34+26]
        z13 := src[i*34+27]
        r14 := src[i*34+28]
        z14 := src[i*34+29]
        r15 := src[i*34+30]
        z15 := src[i*34+31]
        r16 := src[i*34+32]
        z16 := src[i*34+33]
        term0 := ((z1 - z0) * (((r0 * r0) + (r0 * r1)) + (r1 * r1)))
        term1 := ((z2 - z1) * (((r1 * r1) + (r1 * r2)) + (r2 * r2)))
        term2 := ((z3 - z2) * (((r2 * r2) + (r2 * r3)) + (r3 * r3)))
        term3 := ((z4 - z3) * (((r3 * r3) + (r3 * r4)) + (r4 * r4)))
        term4 := ((z5 - z4) * (((r4 * r4) + (r4 * r5)) + (r5 * r5)))
        term5 := ((z6 - z5) * (((r5 * r5) + (r5 * r6)) + (r6 * r6)))
        term6 := ((z7 - z6) * (((r6 * r6) + (r6 * r7)) + (r7 * r7)))
        term7 := ((z8 - z7) * (((r7 * r7) + (r7 * r8)) + (r8 * r8)))
        term8 := ((z9 - z8) * (((r8 * r8) + (r8 * r9)) + (r9 * r9)))
        term9 := ((z10 - z9) * (((r9 * r9) + (r9 * r10)) + (r10 * r10)))
        term10 := ((z11 - z10) * (((r10 * r10) + (r10 * r11)) + (r11 * r11)))
        term11 := ((z12 - z11) * (((r11 * r11) + (r11 * r12)) + (r12 * r12)))
        term12 := ((z13 - z12) * (((r12 * r12) + (r12 * r13)) + (r13 * r13)))
        term13 := ((z14 - z13) * (((r13 * r13) + (r13 * r14)) + (r14 * r14)))
        term14 := ((z15 - z14) * (((r14 * r14) + (r14 * r15)) + (r15 * r15)))
        term15 := ((z16 - z15) * (((r15 * r15) + (r15 * r16)) + (r16 * r16)))
        pair0 := (term0 + term8)
        pair1 := (term1 + term9)
        pair2 := (term2 + term10)
        pair3 := (term3 + term11)
        pair4 := (term4 + term12)
        pair5 := (term5 + term13)
        pair6 := (term6 + term14)
        pair7 := (term7 + term15)
        sum16 := (((pair0 + pair1) + (pair2 + pair3)) + ((pair4 + pair5) + (pair6 + pair7)))
        capacity := ((sum16 * 3.141592653589793) / 3.0)
        dst[i*1+0] = capacity
    }
}

//export e1_visual
func e1_visual(raw *C.double,n C.ulonglong,buf *C.double,m C.ulonglong) {
    src := unsafe.Slice((*float64)(unsafe.Pointer(raw)),int(n))
    dst := unsafe.Slice((*float64)(unsafe.Pointer(buf)),int(m))
    for i:=0; i<len(src)/2; i++ {
        a := src[i*2+0]
        b := src[i*2+1]
        hit := (a * b)
        unionval := ((a + b) - hit)
        mismatch := (unionval - hit)
        dst[i*3+0] = hit
        dst[i*3+1] = unionval
        dst[i*3+2] = mismatch
    }
}

