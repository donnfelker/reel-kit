"""Remove isolated lint specks on the dark shirt: tiny bright dots well above their local median, on dark fabric, with no
other candidates nearby (keeps the mic's printed text and LED). Pixels are replaced by the local median."""
import cv2, numpy as np, subprocess, sys
K=9; DIFF=14; DARK=60; MAXA=12; ISO=25; FLAT=5.0; W2=21
def mask_for(f):
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    med=cv2.medianBlur(g,K)
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)
    # flatness: std of the speck-free median over a W2 window; seams, collar edges and the mic are textured
    mf=med.astype(np.float32); mu=cv2.blur(mf,(W2,W2)); sd=np.sqrt(np.maximum(cv2.blur(mf*mf,(W2,W2))-mu*mu,0))
    cand=((g.astype(int)-med>DIFF)&(med<DARK)&(hsv[...,1]<90)&((sd<FLAT)|(g.astype(int)-med>40))).astype(np.uint8)  # very bright dots count even beside a seam
    n,lab,st,_=cv2.connectedComponentsWithStats(cand,8)
    keep=np.zeros(n,bool); keep[1:]=st[1:,cv2.CC_STAT_AREA]<=MAXA
    small=keep[lab].astype(np.uint8)
    # isolation: a speck's ISOxISO window holds only its own pixels
    cnt=cv2.boxFilter(cand.astype(np.float32),-1,(ISO,ISO),normalize=False)
    area=st[:,cv2.CC_STAT_AREA][lab]
    iso=(cnt<=area+0.5)&(small>0)
    m=cv2.dilate(iso.astype(np.uint8),np.ones((3,3),np.uint8))
    return m,cv2.medianBlur(f,K)
if __name__=="__main__":
    src,dst=sys.argv[1:3]
    cap=cv2.VideoCapture(src); W=int(cap.get(3)); H=int(cap.get(4)); fps=cap.get(5)
    p=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(fps),"-i","-",
        "-i",src,"-map","0:v","-map","1:a","-c:v","libx264","-crf","16","-preset","medium","-pix_fmt","yuv420p","-c:a","copy",dst],stdin=subprocess.PIPE)
    tot=0;fr=0
    while True:
        ok,f=cap.read()
        if not ok: break
        m,med=mask_for(f); f[m>0]=med[m>0]; tot+=int(m.sum()); fr+=1
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait(); print(fr,"frames, avg px fixed/frame",round(tot/max(fr,1),1))
