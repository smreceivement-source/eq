import subprocess, numpy as np, sys, json
from ultralytics import YOLO
m=YOLO('yolov8n-seg.pt')
clips=[("3342",0.5),("3285",0.2),("2852",0.0),("3483",1.0)]
base=sys.argv[1]; out={}
for c,ss in clips:
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(ss),"-t","5.2","-i",f"{base}/raw_{c}.mov","-vf","fps=30,scale=540:960","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    fr=np.frombuffer(raw,np.uint8).reshape(-1,960,540,3)[:150]
    tops=[];bots=[]
    for f in fr:
        r=m(f[:,:,::-1].copy(),classes=[0],verbose=False)[0]
        b=r.boxes.xyxy.cpu().numpy(); a=(b[:,2]-b[:,0])*(b[:,3]-b[:,1]); i=a.argmax()
        tops.append(float(b[i,1]*2)); bots.append(float(b[i,3]*2))
    out[c]={"top":tops,"bot":bots}
    print(c,len(tops),"top range %.0f-%.0f"%(min(tops),max(tops)))
json.dump(out,open(sys.argv[2],'w'))
