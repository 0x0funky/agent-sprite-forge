from PIL import Image
from pathlib import Path
import numpy as np,json,hashlib
names='锈蚀刀骸 灯芯僧 髓蛛织者 苔甲狱卒 无面替身'.split()
acts=[
 dict(walk=([0,1,2,3],[200,140,200,140]),attack=([4,5,6,7,12],[200,100,120,140,160]),hurt=([8,9,10],[80,140,460]),defeat=([10,11],[180,720])),
 dict(cast=([4,5,6,7,0],[280,80,120,420,160]),guard=([8,9,0],[140,160,180]),hurt=([10,11],[160,620])),
 dict(attack=([4,5,6,7],[220,300,180,160]),hurt=([8,9,10,11],[100,100,100,520])),
 dict(walk=([0,1,2,3],[260,180,260,180]),attack=([4,5,6,7,12],[220,140,220,140,240]),hurt=([8,9,10,11],[100,100,180,540])),
 dict(attack=([4,5,6,7,8,9],[440,80,100,180,180,220]),hurt=([4,10,11],[120,120,580]))]
board=Image.new('RGB',(128*4,96*17),'#263544')
def blank():return Image.new('RGBA',(128,96))
def savegif(frames,ms,path,scale):
 out=[]
 for p in frames:
  b=Image.new('RGB',p.size,'#243343');b.paste(p,mask=p)
  out.append(b.resize((p.width*scale,p.height*scale),0))
 out[0].save(path,save_all=True,append_images=out[1:],duration=ms,loop=0,disposal=2)
rows=0
clips=[]
for i,n in enumerate(names):
 root=Path(n);root.mkdir(exist_ok=True)
 frames=[]
 for j in range(16 if i in (0,3) else 12):
  # 包含越过格线的刀尖，按原画的身体位置定位。
  r,c=divmod(j,4)
  if j>=12:
   s=Image.open('art/idle.png');r=int(i==3);unit=443.5
   left=round(c*unit);right=round((c+1)*unit)
   origin=left+([235,228,228,225][c] if i==0 else 213)
   ratio=[.165,0,0,.176][i];floor=[393,347][r]
  else:
   s=Image.open(f'art/{i}.png');unit=362
   edges=[0,362,724,1086,1448]
   if r==1:
    edges[1:4]=[[362,683,1104],[362,724,1086],[362,724,1042],[355,724,1066],[362,724,1078]][i]
   left,right=edges[c:c+2]
   if i==4 and j==5:right=724
   if i==4 and j==6:left=640
   origin=c*362+[158,150,181,176,160][i]
   ratio=[.2,.24,.21,.22,.235][i]
   floor=[[316,287,282],[310,302,306],[0,0,0],[286,284,286],[295,291,293]][i][r]
  a=np.array(s.crop((left,round(r*unit),right,round((r+1)*unit)))).astype(int)
  a=a[:,:,:3]
  mask=a[:,:,2]-np.maximum(a[:,:,0],a[:,:,1])<96
  if i==4 and j in (5,6):
   yy,xx=np.indices(mask.shape)
   mask &= ((xx+left<640)|(yy<160)|(yy>234)) if j==5 else ((xx+left>=724)|((yy>=160)&(yy<=234)))
  p=Image.fromarray(a.astype('uint8'));p.putalpha(Image.fromarray(mask))
  q=p.resize(tuple(round(v*ratio) for v in p.size),Image.Resampling.BOX)
  q.putalpha(q.getchannel('A').point(lambda v:255 if v>(48 if i==2 else 110) else 0))
  f=blank()
  y=84-round(floor*ratio) if i!=2 else [2,2,2,2,7,18,18,13,1,12,23,23][j]
  x=64-round((origin-left)*ratio)
  if i==0 and j==0:x+=2
  f.alpha_composite(q,(x,y))
  assert sum(f.getchannel('A').histogram()[255:])==q.getchannel('A').histogram()[255],(i,j)
  frames.append(f)
 # 同一角色的全部动作共享色表。
 strip=Image.new('RGB',(128*len(frames),96),'#130c20')
 for j,f in enumerate(frames):strip.paste(f,(128*j,0),f)
 pal=strip.quantize(48,dither=0)
 for j,f in enumerate(frames):
  t=strip.crop((128*j,0,128*j+128,96)).quantize(palette=pal,dither=0).convert('RGBA')
  # 仅清理直接接触透明背景的蓝边。
  rgb=np.array(t).astype(int)
  a=np.array(f)[:,:,3]>0
  edge=a & ~np.logical_and.reduce([np.roll(a,k,axis) for axis in (0,1) for k in (-1,1)])
  rgb[:,:,2][edge]=np.minimum(rgb[:,:,2],np.minimum(rgb[:,:,0],rgb[:,:,1])+8)[edge]
  t=Image.fromarray(rgb.astype('uint8'))
  t.putalpha(f.getchannel('A'));frames[j]=t
  board.paste(t,(j%4*128,(rows+j//4)*96),t)
 rows+=len(frames)//4
 idle=[12,13,14,15] if i in (0,3) else [0,1,2,3]
 seq=[];times=[]
 for act,(ids,ms) in dict(idle=(idle,[260,240,280,220]),**acts[i]).items():
  d=root/act;clean=d/'clean';clean.mkdir(exist_ok=True,parents=True)
  sheet=Image.new('RGBA',(128*len(ids),96))
  hashes=[]
  for k,j in enumerate(ids):
   file=clean/f'frame_{k:03}.png';frames[j].save(file)
   hashes.append(hashlib.sha256(file.read_bytes()).hexdigest())
   sheet.paste(frames[j],(128*k,0))
  sheet.save(d/'sheet.png')
  loop=act in ('idle','walk')
  meta=dict(schema='forge-frame-selection/v2',sourceDirectory='clean',sourceHashes=hashes,start=0,endExclusive=len(ids),sourceIndices=list(range(len(ids))),durations_ms=ms,loopPolicy='cycle' if loop else 'oneshot',events=[],status='selected',method='host_image',tickHz=50,ticks=[m//20 for m in ms])
  (d/'selection.json').write_text(json.dumps(meta))
  savegif([frames[j] for j in ids],ms,d/'preview.gif',3)
  seq.extend(frames[j] for j in ids);times.extend(ms)
 savegif(seq,times,root/'preview.gif',4)
 clips.append((seq,np.cumsum(times)))
board.save('review.png')
# 总览按各动作原始时长同步播放，较早结束的角色保留末帧。
overview=[];ticks=sorted({0,*[int(t) for _,ts in clips for t in ts]})
for t in ticks[:-1]:
 b=Image.new('RGBA',(640,96))
 for i,(seq,ts) in enumerate(clips):b.paste(seq[min(len(seq)-1,ts.searchsorted(t,side='right'))],(i*128,0))
 overview.append(b)
savegif(overview,np.diff(ticks).tolist(),'preview.gif',2)
