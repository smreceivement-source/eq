import subprocess, numpy as np, json, sys
tr=json.load(open('c27t/track.json'))
clips=[("3342",0.5,1),("3285",0.2,2),("2852",0.0,3),("3483",1.0,4)]
W,H,WH=1080,1920,1440
for c,ss,i in clips:
    top=np.array(tr[c]["top"])
    lo,hi=np.percentile(top,5),np.percentile(top,95)
    # map: standing (top~lo) -> y0=0 ; fully bent (top~hi) -> y0=480
    y=np.clip((top-lo)/(hi-lo),0,1)*(H-WH)
    k=np.ones(21)/21; yp=np.pad(y,10,mode='edge'); y=np.convolve(yp,k,'valid')  # smooth ~0.7s
    y=np.round(y).astype(int)
    dec=subprocess.Popen(["ffmpeg","-v","error","-ss",str(ss),"-t","5.2","-i",f"c27dl/raw_{c}.mov","-vf","fps=30,scale=1080:1920:flags=lanczos","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1440","-r","30","-i","-","-i",f"c27/ov34/slide_0{i}.png",
        "-filter_complex","[0:v][1:v]overlay=0:0,format=yuv420p","-frames:v","150","-an","-c:v","libx264","-preset","slow","-crf","17","-movflags","+faststart",f"c27/out34/MOUSSA_carosello_0{i}.mp4"],stdin=subprocess.PIPE)
    for n in range(150):
        b=dec.stdout.read(W*H*3)
        if len(b)<W*H*3: break
        f=np.frombuffer(b,np.uint8).reshape(H,W,3)
        enc.stdin.write(f[y[n]:y[n]+WH].tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    print(c,"y0 range",y.min(),y.max())
