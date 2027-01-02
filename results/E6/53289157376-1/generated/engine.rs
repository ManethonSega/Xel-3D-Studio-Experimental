#![allow(unused_parens)]
use std::slice;

#[no_mangle]
pub unsafe extern "C" fn e1_motion(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/6 {
        let d: f64 = src[i*6+0];
        let a: f64 = src[i*6+1];
        let b: f64 = src[i*6+2];
        let c: f64 = src[i*6+3];
        let co: f64 = src[i*6+4];
        let si: f64 = src[i*6+5];
        let x: f64 = (a * co);
        let y: f64 = (a * si);
        let u: f64 = (d - x);
        let v: f64 = (-y);
        let w: f64 = (((u * u) + (v * v))).sqrt();
        let pr: f64 = ((((b * b) - (c * c)) + (w * w)) / (2.0f64 * w));
        let ht: f64 = ((0.0f64).max(((b * b) - (pr * pr)))).sqrt();
        let tx: f64 = (x + (((u * pr) - (v * ht)) / w));
        let ty: f64 = (y + (((v * pr) + (u * ht)) / w));
        dst[i*5+0] = d;
        dst[i*5+1] = x;
        dst[i*5+2] = y;
        dst[i*5+3] = tx;
        dst[i*5+4] = ty;
    }
}

#[no_mangle]
pub unsafe extern "C" fn e1_clearance(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/5 {
        let d: f64 = src[i*5+0];
        let x: f64 = src[i*5+1];
        let y: f64 = src[i*5+2];
        let tx: f64 = src[i*5+3];
        let ty: f64 = src[i*5+4];
        let vx0: f64 = (x - 0.0f64);
        let vy0: f64 = (y - 0.0f64);
        let ll0: f64 = ((vx0 * vx0) + (vy0 * vy0));
        let ex1: f64 = (d - 0.0f64);
        let ey1: f64 = (0.0f64 - 0.0f64);
        let t1: f64 = (1.0f64).min((0.0f64).max((((ex1 * vx0) + (ey1 * vy0)) / ll0)));
        let ax1: f64 = (ex1 - (t1 * vx0));
        let ay1: f64 = (ey1 - (t1 * vy0));
        let sq1: f64 = ((ax1 * ax1) + (ay1 * ay1));
        let ex3: f64 = (tx - 0.0f64);
        let ey3: f64 = (ty - 0.0f64);
        let t3: f64 = (1.0f64).min((0.0f64).max((((ex3 * vx0) + (ey3 * vy0)) / ll0)));
        let ax3: f64 = (ex3 - (t3 * vx0));
        let ay3: f64 = (ey3 - (t3 * vy0));
        let sq3: f64 = ((ax3 * ax3) + (ay3 * ay3));
        let vx1: f64 = (tx - x);
        let vy1: f64 = (ty - y);
        let ll1: f64 = ((vx1 * vx1) + (vy1 * vy1));
        let ex4: f64 = (0.0f64 - x);
        let ey4: f64 = (0.0f64 - y);
        let t4: f64 = (1.0f64).min((0.0f64).max((((ex4 * vx1) + (ey4 * vy1)) / ll1)));
        let ax4: f64 = (ex4 - (t4 * vx1));
        let ay4: f64 = (ey4 - (t4 * vy1));
        let sq4: f64 = ((ax4 * ax4) + (ay4 * ay4));
        let ex5: f64 = (d - x);
        let ey5: f64 = (0.0f64 - y);
        let t5: f64 = (1.0f64).min((0.0f64).max((((ex5 * vx1) + (ey5 * vy1)) / ll1)));
        let ax5: f64 = (ex5 - (t5 * vx1));
        let ay5: f64 = (ey5 - (t5 * vy1));
        let sq5: f64 = ((ax5 * ax5) + (ay5 * ay5));
        let vx2: f64 = (tx - d);
        let vy2: f64 = (ty - 0.0f64);
        let ll2: f64 = ((vx2 * vx2) + (vy2 * vy2));
        let ex8: f64 = (0.0f64 - d);
        let ey8: f64 = (0.0f64 - 0.0f64);
        let t8: f64 = (1.0f64).min((0.0f64).max((((ex8 * vx2) + (ey8 * vy2)) / ll2)));
        let ax8: f64 = (ex8 - (t8 * vx2));
        let ay8: f64 = (ey8 - (t8 * vy2));
        let sq8: f64 = ((ax8 * ax8) + (ay8 * ay8));
        let ex10: f64 = (x - d);
        let ey10: f64 = (y - 0.0f64);
        let t10: f64 = (1.0f64).min((0.0f64).max((((ex10 * vx2) + (ey10 * vy2)) / ll2)));
        let ax10: f64 = (ex10 - (t10 * vx2));
        let ay10: f64 = (ey10 - (t10 * vy2));
        let sq10: f64 = ((ax10 * ax10) + (ay10 * ay10));
        let gap: f64 = (((((((((ll0).min(sq1)).min(sq3)).min(ll1)).min(sq4)).min(sq5)).min(ll2)).min(sq8)).min(sq10)).sqrt();
        dst[i*1+0] = gap;
    }
}

#[no_mangle]
pub unsafe extern "C" fn e1_geometry(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/3 {
        let a: f64 = src[i*3+0];
        let width: f64 = src[i*3+1];
        let depth: f64 = src[i*3+2];
        let x0: f64 = ((-width) / 2.0f64);
        let x1: f64 = (a + (width / 2.0f64));
        let y0: f64 = ((-width) / 2.0f64);
        let y1: f64 = (width / 2.0f64);
        let z0: f64 = 0.0f64;
        let vol: f64 = (((x1 - x0) * width) * depth);
        dst[i*25+0] = x0;
        dst[i*25+1] = y0;
        dst[i*25+2] = z0;
        dst[i*25+3] = x1;
        dst[i*25+4] = y0;
        dst[i*25+5] = z0;
        dst[i*25+6] = x1;
        dst[i*25+7] = y1;
        dst[i*25+8] = z0;
        dst[i*25+9] = x0;
        dst[i*25+10] = y1;
        dst[i*25+11] = z0;
        dst[i*25+12] = x0;
        dst[i*25+13] = y0;
        dst[i*25+14] = depth;
        dst[i*25+15] = x1;
        dst[i*25+16] = y0;
        dst[i*25+17] = depth;
        dst[i*25+18] = x1;
        dst[i*25+19] = y1;
        dst[i*25+20] = depth;
        dst[i*25+21] = x0;
        dst[i*25+22] = y1;
        dst[i*25+23] = depth;
        dst[i*25+24] = vol;
    }
}

#[no_mangle]
pub unsafe extern "C" fn e1_beam(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/5 {
        let a: f64 = src[i*5+0];
        let width: f64 = src[i*5+1];
        let depth: f64 = src[i*5+2];
        let force: f64 = src[i*5+3];
        let modulus: f64 = src[i*5+4];
        let inertia: f64 = ((((depth * width) * width) * width) / 12.0f64);
        let bend: f64 = (force / (modulus * inertia));
        let dy: f64 = (bend * (((((a * a) * a) / 3.0f64) + ((5.0f64 * a) * a)) + (25.0f64 * a)));
        let strain: f64 = (((bend * (a + 5.0f64)) * width) / 2.0f64);
        dst[i*2+0] = dy;
        dst[i*2+1] = strain;
    }
}

#[no_mangle]
pub unsafe extern "C" fn e1_frustum(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/34 {
        let r0: f64 = src[i*34+0];
        let z0: f64 = src[i*34+1];
        let r1: f64 = src[i*34+2];
        let z1: f64 = src[i*34+3];
        let r2: f64 = src[i*34+4];
        let z2: f64 = src[i*34+5];
        let r3: f64 = src[i*34+6];
        let z3: f64 = src[i*34+7];
        let r4: f64 = src[i*34+8];
        let z4: f64 = src[i*34+9];
        let r5: f64 = src[i*34+10];
        let z5: f64 = src[i*34+11];
        let r6: f64 = src[i*34+12];
        let z6: f64 = src[i*34+13];
        let r7: f64 = src[i*34+14];
        let z7: f64 = src[i*34+15];
        let r8: f64 = src[i*34+16];
        let z8: f64 = src[i*34+17];
        let r9: f64 = src[i*34+18];
        let z9: f64 = src[i*34+19];
        let r10: f64 = src[i*34+20];
        let z10: f64 = src[i*34+21];
        let r11: f64 = src[i*34+22];
        let z11: f64 = src[i*34+23];
        let r12: f64 = src[i*34+24];
        let z12: f64 = src[i*34+25];
        let r13: f64 = src[i*34+26];
        let z13: f64 = src[i*34+27];
        let r14: f64 = src[i*34+28];
        let z14: f64 = src[i*34+29];
        let r15: f64 = src[i*34+30];
        let z15: f64 = src[i*34+31];
        let r16: f64 = src[i*34+32];
        let z16: f64 = src[i*34+33];
        let term0: f64 = ((z1 - z0) * (((r0 * r0) + (r0 * r1)) + (r1 * r1)));
        let term1: f64 = ((z2 - z1) * (((r1 * r1) + (r1 * r2)) + (r2 * r2)));
        let term2: f64 = ((z3 - z2) * (((r2 * r2) + (r2 * r3)) + (r3 * r3)));
        let term3: f64 = ((z4 - z3) * (((r3 * r3) + (r3 * r4)) + (r4 * r4)));
        let term4: f64 = ((z5 - z4) * (((r4 * r4) + (r4 * r5)) + (r5 * r5)));
        let term5: f64 = ((z6 - z5) * (((r5 * r5) + (r5 * r6)) + (r6 * r6)));
        let term6: f64 = ((z7 - z6) * (((r6 * r6) + (r6 * r7)) + (r7 * r7)));
        let term7: f64 = ((z8 - z7) * (((r7 * r7) + (r7 * r8)) + (r8 * r8)));
        let term8: f64 = ((z9 - z8) * (((r8 * r8) + (r8 * r9)) + (r9 * r9)));
        let term9: f64 = ((z10 - z9) * (((r9 * r9) + (r9 * r10)) + (r10 * r10)));
        let term10: f64 = ((z11 - z10) * (((r10 * r10) + (r10 * r11)) + (r11 * r11)));
        let term11: f64 = ((z12 - z11) * (((r11 * r11) + (r11 * r12)) + (r12 * r12)));
        let term12: f64 = ((z13 - z12) * (((r12 * r12) + (r12 * r13)) + (r13 * r13)));
        let term13: f64 = ((z14 - z13) * (((r13 * r13) + (r13 * r14)) + (r14 * r14)));
        let term14: f64 = ((z15 - z14) * (((r14 * r14) + (r14 * r15)) + (r15 * r15)));
        let term15: f64 = ((z16 - z15) * (((r15 * r15) + (r15 * r16)) + (r16 * r16)));
        let pair0: f64 = (term0 + term8);
        let pair1: f64 = (term1 + term9);
        let pair2: f64 = (term2 + term10);
        let pair3: f64 = (term3 + term11);
        let pair4: f64 = (term4 + term12);
        let pair5: f64 = (term5 + term13);
        let pair6: f64 = (term6 + term14);
        let pair7: f64 = (term7 + term15);
        let sum16: f64 = (((pair0 + pair1) + (pair2 + pair3)) + ((pair4 + pair5) + (pair6 + pair7)));
        let capacity: f64 = ((sum16 * 3.141592653589793f64) / 3.0f64);
        dst[i*1+0] = capacity;
    }
}

#[no_mangle]
pub unsafe extern "C" fn e1_visual(raw:*const f64,n:usize,buf:*mut f64,m:usize) {
    let src=slice::from_raw_parts(raw,n);
    let dst=slice::from_raw_parts_mut(buf,m);
    for i in 0..n/2 {
        let a: f64 = src[i*2+0];
        let b: f64 = src[i*2+1];
        let hit: f64 = (a * b);
        let unionval: f64 = ((a + b) - hit);
        let mismatch: f64 = (unionval - hit);
        dst[i*3+0] = hit;
        dst[i*3+1] = unionval;
        dst[i*3+2] = mismatch;
    }
}

