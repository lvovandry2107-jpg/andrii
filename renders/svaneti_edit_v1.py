import subprocess,sys
S=sys.argv[1]
M0=13.51; beats=[0.09,0.63,1.16,1.72,2.3,2.86,3.41,3.97,4.53,5.09,5.64,6.22,6.78,7.34,7.89,8.45,9.03,9.59,10.15,10.7,11.26,11.82,12.38,12.96,13.51,14.07,14.63,15.19,15.74,16.32,16.88,17.41,18.0,18.55,19.11,19.67,20.22,20.78,21.36,21.92,22.48,23.03,23.59,24.15,24.71,25.26,25.84,26.4,26.96,27.52,28.07,28.63,29.21,29.77,30.33,30.88,31.44,32.0,32.58,33.13,33.69,34.25,34.81,35.36,35.92,36.5]
B=[round(b-M0,3) for b in beats if b>=M0]
# (clip, src_start, n_beats)
plan=[("8693",0.0,6),("8604",2.0,2),("8612",0.0,2),("8603",3.0,2),("8617",0.3,2),("8613",2.0,2),
("8620",0.0,2),("8661",0.0,2),("8665",0.0,2),("8665",4.2,2),("8661",6.0,2),("8685",3.0,2),
("8689",0.0,4),("8691",4.0,2),("8693",7.0,2),("9555",2.9,4)]
i=0; ins=[]; fc=[]
for k,(c,ss,n) in enumerate(plan):
    d=B[i+n]-B[i]; i+=n
    ins+=["-ss",str(ss),"-t",str(d+0.1),"-i",f"{S}/src/{c}.mp4"]
    fc.append(f"[{k}:v]trim=duration={d:.3f},setpts=PTS-STARTPTS,fps=30,format=yuv420p[v{k}]")
total=B[i]; print("total",total)
fc.append("".join(f"[v{k}]" for k in range(len(plan)))+f"concat=n={len(plan)}:v=1:a=0,eq=contrast=1.06:saturation=1.15,fade=t=out:st={total-0.5:.2f}:d=0.5[v]")
a=len(plan)
ins+=["-ss",str(M0),"-t",str(total),"-i",f"{S}/music/Believe In Yourself.mp3"]
fc.append(f"[{a}:a]afade=t=in:d=0.05,afade=t=out:st={total-1.2:.2f}:d=1.2,loudnorm=I=-14:TP=-1[a]")
cmd=["ffmpeg","-v","error","-y"]+ins+["-filter_complex",";".join(fc),"-map","[v]","-map","[a]","-c:v","libx264","-crf","23","-preset","medium","-c:a","aac","-b:a","128k","-movflags","+faststart","-t",f"{total:.3f}",sys.argv[2]]
subprocess.run(cmd,check=True)
