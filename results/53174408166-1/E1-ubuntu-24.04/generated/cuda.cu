
extern "C" __global__ void e1_motion(const double* src, double* dst, long long rows) {
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {
        double d = src[i*6+0];
        double a = src[i*6+1];
        double b = src[i*6+2];
        double c = src[i*6+3];
        double co = src[i*6+4];
        double si = src[i*6+5];
        double x = (a * co);
        double y = (a * si);
        double u = (d - x);
        double v = (-y);
        double w = sqrt(((u * u) + (v * v)));
        double pr = ((((b * b) - (c * c)) + (w * w)) / (2.0 * w));
        double ht = sqrt(fmax(0.0,((b * b) - (pr * pr))));
        double tx = (x + (((u * pr) - (v * ht)) / w));
        double ty = (y + (((v * pr) + (u * ht)) / w));
        dst[i*5+0] = d;
        dst[i*5+1] = x;
        dst[i*5+2] = y;
        dst[i*5+3] = tx;
        dst[i*5+4] = ty;
    }
}

extern "C" __global__ void e1_clearance(const double* src, double* dst, long long rows) {
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {
        double d = src[i*5+0];
        double x = src[i*5+1];
        double y = src[i*5+2];
        double tx = src[i*5+3];
        double ty = src[i*5+4];
        double vx0 = (x - 0.0);
        double vy0 = (y - 0.0);
        double ll0 = ((vx0 * vx0) + (vy0 * vy0));
        double ex1 = (d - 0.0);
        double ey1 = (0.0 - 0.0);
        double t1 = fmin(1.0,fmax(0.0,(((ex1 * vx0) + (ey1 * vy0)) / ll0)));
        double ax1 = (ex1 - (t1 * vx0));
        double ay1 = (ey1 - (t1 * vy0));
        double sq1 = ((ax1 * ax1) + (ay1 * ay1));
        double ex3 = (tx - 0.0);
        double ey3 = (ty - 0.0);
        double t3 = fmin(1.0,fmax(0.0,(((ex3 * vx0) + (ey3 * vy0)) / ll0)));
        double ax3 = (ex3 - (t3 * vx0));
        double ay3 = (ey3 - (t3 * vy0));
        double sq3 = ((ax3 * ax3) + (ay3 * ay3));
        double vx1 = (tx - x);
        double vy1 = (ty - y);
        double ll1 = ((vx1 * vx1) + (vy1 * vy1));
        double ex4 = (0.0 - x);
        double ey4 = (0.0 - y);
        double t4 = fmin(1.0,fmax(0.0,(((ex4 * vx1) + (ey4 * vy1)) / ll1)));
        double ax4 = (ex4 - (t4 * vx1));
        double ay4 = (ey4 - (t4 * vy1));
        double sq4 = ((ax4 * ax4) + (ay4 * ay4));
        double ex5 = (d - x);
        double ey5 = (0.0 - y);
        double t5 = fmin(1.0,fmax(0.0,(((ex5 * vx1) + (ey5 * vy1)) / ll1)));
        double ax5 = (ex5 - (t5 * vx1));
        double ay5 = (ey5 - (t5 * vy1));
        double sq5 = ((ax5 * ax5) + (ay5 * ay5));
        double vx2 = (tx - d);
        double vy2 = (ty - 0.0);
        double ll2 = ((vx2 * vx2) + (vy2 * vy2));
        double ex8 = (0.0 - d);
        double ey8 = (0.0 - 0.0);
        double t8 = fmin(1.0,fmax(0.0,(((ex8 * vx2) + (ey8 * vy2)) / ll2)));
        double ax8 = (ex8 - (t8 * vx2));
        double ay8 = (ey8 - (t8 * vy2));
        double sq8 = ((ax8 * ax8) + (ay8 * ay8));
        double ex10 = (x - d);
        double ey10 = (y - 0.0);
        double t10 = fmin(1.0,fmax(0.0,(((ex10 * vx2) + (ey10 * vy2)) / ll2)));
        double ax10 = (ex10 - (t10 * vx2));
        double ay10 = (ey10 - (t10 * vy2));
        double sq10 = ((ax10 * ax10) + (ay10 * ay10));
        double gap = sqrt(fmin(fmin(fmin(fmin(fmin(fmin(fmin(fmin(ll0,sq1),sq3),ll1),sq4),sq5),ll2),sq8),sq10));
        dst[i*1+0] = gap;
    }
}

extern "C" __global__ void e1_geometry(const double* src, double* dst, long long rows) {
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {
        double a = src[i*3+0];
        double width = src[i*3+1];
        double depth = src[i*3+2];
        double x0 = ((-width) / 2.0);
        double x1 = (a + (width / 2.0));
        double y0 = ((-width) / 2.0);
        double y1 = (width / 2.0);
        double z0 = 0.0;
        double vol = (((x1 - x0) * width) * depth);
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

extern "C" __global__ void e1_beam(const double* src, double* dst, long long rows) {
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {
        double a = src[i*5+0];
        double width = src[i*5+1];
        double depth = src[i*5+2];
        double force = src[i*5+3];
        double modulus = src[i*5+4];
        double inertia = ((((depth * width) * width) * width) / 12.0);
        double bend = (force / (modulus * inertia));
        double dy = (bend * (((((a * a) * a) / 3.0) + ((5.0 * a) * a)) + (25.0 * a)));
        double strain = (((bend * (a + 5.0)) * width) / 2.0);
        dst[i*2+0] = dy;
        dst[i*2+1] = strain;
    }
}

extern "C" __global__ void e1_frustum(const double* src, double* dst, long long rows) {
    long long i = blockDim.x * blockIdx.x + threadIdx.x;
    if(i<rows) {
        double r0 = src[i*34+0];
        double z0 = src[i*34+1];
        double r1 = src[i*34+2];
        double z1 = src[i*34+3];
        double r2 = src[i*34+4];
        double z2 = src[i*34+5];
        double r3 = src[i*34+6];
        double z3 = src[i*34+7];
        double r4 = src[i*34+8];
        double z4 = src[i*34+9];
        double r5 = src[i*34+10];
        double z5 = src[i*34+11];
        double r6 = src[i*34+12];
        double z6 = src[i*34+13];
        double r7 = src[i*34+14];
        double z7 = src[i*34+15];
        double r8 = src[i*34+16];
        double z8 = src[i*34+17];
        double r9 = src[i*34+18];
        double z9 = src[i*34+19];
        double r10 = src[i*34+20];
        double z10 = src[i*34+21];
        double r11 = src[i*34+22];
        double z11 = src[i*34+23];
        double r12 = src[i*34+24];
        double z12 = src[i*34+25];
        double r13 = src[i*34+26];
        double z13 = src[i*34+27];
        double r14 = src[i*34+28];
        double z14 = src[i*34+29];
        double r15 = src[i*34+30];
        double z15 = src[i*34+31];
        double r16 = src[i*34+32];
        double z16 = src[i*34+33];
        double term0 = ((z1 - z0) * (((r0 * r0) + (r0 * r1)) + (r1 * r1)));
        double term1 = ((z2 - z1) * (((r1 * r1) + (r1 * r2)) + (r2 * r2)));
        double term2 = ((z3 - z2) * (((r2 * r2) + (r2 * r3)) + (r3 * r3)));
        double term3 = ((z4 - z3) * (((r3 * r3) + (r3 * r4)) + (r4 * r4)));
        double term4 = ((z5 - z4) * (((r4 * r4) + (r4 * r5)) + (r5 * r5)));
        double term5 = ((z6 - z5) * (((r5 * r5) + (r5 * r6)) + (r6 * r6)));
        double term6 = ((z7 - z6) * (((r6 * r6) + (r6 * r7)) + (r7 * r7)));
        double term7 = ((z8 - z7) * (((r7 * r7) + (r7 * r8)) + (r8 * r8)));
        double term8 = ((z9 - z8) * (((r8 * r8) + (r8 * r9)) + (r9 * r9)));
        double term9 = ((z10 - z9) * (((r9 * r9) + (r9 * r10)) + (r10 * r10)));
        double term10 = ((z11 - z10) * (((r10 * r10) + (r10 * r11)) + (r11 * r11)));
        double term11 = ((z12 - z11) * (((r11 * r11) + (r11 * r12)) + (r12 * r12)));
        double term12 = ((z13 - z12) * (((r12 * r12) + (r12 * r13)) + (r13 * r13)));
        double term13 = ((z14 - z13) * (((r13 * r13) + (r13 * r14)) + (r14 * r14)));
        double term14 = ((z15 - z14) * (((r14 * r14) + (r14 * r15)) + (r15 * r15)));
        double term15 = ((z16 - z15) * (((r15 * r15) + (r15 * r16)) + (r16 * r16)));
        double pair0 = (term0 + term8);
        double pair1 = (term1 + term9);
        double pair2 = (term2 + term10);
        double pair3 = (term3 + term11);
        double pair4 = (term4 + term12);
        double pair5 = (term5 + term13);
        double pair6 = (term6 + term14);
        double pair7 = (term7 + term15);
        double sum16 = (((pair0 + pair1) + (pair2 + pair3)) + ((pair4 + pair5) + (pair6 + pair7)));
        double capacity = ((sum16 * 3.141592653589793) / 3.0);
        dst[i*1+0] = capacity;
    }
}

