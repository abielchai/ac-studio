import cv2, subprocess, numpy as np, json, sys, os
import pfade
A=pfade.wandle(r"D:\Agentur Consulting\02. Ads\Ad01 - Terminkalender\A-Roll")
casc=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
res={}
for t in sys.argv[1:]:
    pts=[]
    for ss in (15,35,55,75):
        out=subprocess.run(["ffmpeg","-v","error","-ss",str(ss),"-i",os.path.join(A,f"AZR_{t}.MOV"),"-frames:v","1","-vf","scale=540:960","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
        if len(out)!=540*960: continue
        g=np.frombuffer(out,np.uint8).reshape(960,540)
        f=casc.detectMultiScale(g,1.1,5,minSize=(60,60))
        if len(f):
            x,y,w,h=max(f,key=lambda r:r[2]*r[3]); pts.append(((x+w/2)/540,(y+0.39*h)/960,w/540))
    p=np.median(np.array(pts),axis=0) if pts else None
    res[t]=None if p is None else [round(float(v),4) for v in p]
    print(t,res[t],len(pts))
json.dump(res,open("augen.json","w"),indent=1)
