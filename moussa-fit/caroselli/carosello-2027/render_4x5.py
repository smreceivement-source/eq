import subprocess, numpy as np, json, cv2
tr=json.load(open('c27t/track.json'))
# clip, start, slide, text band bottom (from overlay)
clips=[("3342",0.5,1,283),("3285",0.2,2,300),("2852",0.0,3,304),("3483",1.0,4,285)]
W,H,WH,P=1080,1920,1350,320
for c,ss,i,band in clips:
    top=np.array(tr[c]["top"])
    y=np.clip(top+P-(band+20),0,H+P-WH)
    yp=np.pad(y,12,mode='edge'); y=np.convolve(yp,np.ones(25)/25,'valid')
    y=np.round(y).astype(int)
    dec=subprocess.Popen(["ffmpeg","-v","error","-ss",str(ss),"-t","5.2","-i",f"c27dl/raw_{c}.mov","-vf","fps=30,scale=1080:1920:flags=lanczos","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{WH}","-r","30","-i","-","-i",f"c27/ov45/slide_0{i}.png",
        "-filter_complex","[0:v][1:v]overlay=0:0,format=yuv420p","-frames:v","150","-an","-c:v","libx264","-preset","slow","-crf","17","-movflags","+faststart",f"c27/out45/MOUSSA_carosello_0{i}.mp4"],stdin=subprocess.PIPE)
    ramp=np.linspace(0,1,P)[:,None,None]  # 0 at very top -> 1 at seam
    for n in range(150):
        b=dec.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        f=np.frombuffer(b,np.uint8).reshape(H,W,3)
        if y[n]<P:
            m=f[:P][::-1].astype(np.float32)          # mirror of the top rows
            bl=cv2.GaussianBlur(m,(0,0),28)
            sharp=cv2.GaussianBlur(m,(0,0),6)
            pad=(bl*(1-ramp**3)+sharp*(ramp**3))       # sharper near the seam
            full=np.vstack([pad.astype(np.uint8),f])
        else:
            full=None
        crop=(full[y[n]:y[n]+WH] if full is not None else f[y[n]-P:y[n]-P+WH])
        enc.stdin.write(np.ascontiguousarray(crop).tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    print(c,"y0 range",y.min(),y.max(),"(pad visible when <%d)"%P)
