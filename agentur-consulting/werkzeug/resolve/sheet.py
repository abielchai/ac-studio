import glob,cv2,numpy as np,sys,os
d=sys.argv[1]; fs=sorted(glob.glob(os.path.join(d,'*.png')));ims=[cv2.resize(cv2.imread(f),(270,480)) for f in fs]
for i,f in enumerate(fs): cv2.putText(ims[i],os.path.basename(f)[4:9],(5,25),0,0.8,(0,0,255),2)
while len(ims)%8: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(d+'_sheet.jpg',np.vstack([np.hstack(ims[i:i+8]) for i in range(0,len(ims),8)]))
