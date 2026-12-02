import subprocess,sys,glob
S,U,OUT=sys.argv[1],sys.argv[2],sys.argv[3]
BPM=79.0; beat=60/BPM
src={p.split('IMG_')[1][:4]:p for p in glob.glob(U+'/*.mov')}
# (clip, src_start, beats, zoom)  zoom: slow push-in on holds
plan=[("8693",0.0,4,1),   # hook: ice cave
("8612",8.3,2,0),("8612",11.3,2,0),("8604",4.0,2,0),   # ford + offroad, car moving
("8602",0.0,4,0),("8592",0.5,4,1),                     # valley pan, river + Shkhara
("8617",0.2,2,0),("8620",9.0,4,1),                     # feet -> meadow
("8665",0.0,2,0),("8665",3.0,2,0),("8661",0.0,2,0),("8661",6.0,2,1),
("8613",1.0,4,1),("9555",0.0,2,0),                     # dog
("8685",3.5,4,1),("8689",1.0,4,1),("8691",1.5,2,0),("8693",5.0,2,0),
("9555",1.9,4,1)]                                      # pan to Shkhara, end
ins=[];fc=[];t=0
for k,(c,ss,n,z) in enumerate(plan):
    d=n*beat
    ins+=["-ss",str(ss),"-t",f"{d+0.15:.3f}","-i",src[c]]
    zp=f",zoompan=z='1+0.0022*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=360x640:fps=30" if z else ",scale=360:640"
    fc.append(f"[{k}:v:0]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30{zp},trim=duration={d:.3f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{k}]")
    t+=d
grade="eq=contrast=1.12:saturation=1.3:gamma=0.97,vibrance=intensity=0.25,colorbalance=rm=0.03:bm=-0.03,unsharp=5:5:0.4"
fc.append("".join(f"[v{k}]" for k in range(len(plan)))+f"concat=n={len(plan)}:v=1:a=0,{grade},fade=t=in:d=0.25,fade=t=out:st={t-0.8:.2f}:d=0.8[v]")
# guide click: accent on bar downbeats
expr=f"if(lt(mod(t,{beat}),0.03),sin(2*PI*(if(lt(mod(t,{4*beat}),0.03),1600,1000))*t)*exp(-mod(t,{beat})*120)*0.5,0)"
fc.append(f"aevalsrc='{expr}':s=44100:d={t:.3f}[a]")
cmd=["ffmpeg","-v","error","-y"]+ins+["-filter_complex",";".join(fc),"-map","[v]","-map","[a]","-c:v","libx264","-crf","23","-preset","medium","-c:a","aac","-b:a","96k","-movflags","+faststart",OUT]
subprocess.run(cmd,check=True); print("total %.2f s, %d beats"%(t,sum(p[2] for p in plan)))
