from PIL import Image,ImageDraw,ImageChops
import numpy as np,random,math,json,hashlib,subprocess
from pathlib import Path
def blank(size=(96,64)):return Image.new('RGBA',size)
src=Image.open('keys.png').convert('RGB')
base=Image.open('../ranger/master/ranger.png').convert('RGBA')
pal=Image.new('P',(1,1))
colors=[c[:3] for n,c in base.getcolors() if c[3]]+[(255,255,249),(184,188,201)]
pal.putpalette(sum(map(list,colors),[]))
poses=[]
for i,root in enumerate([29,29,214,630,1030,173,626,1044,223,609,1050]):
 p=blank()
 if i<2:
  im=Image.open('breath/clean/frame_%03d.png'%i).convert('RGBA')
  p.alpha_composite(im,(19,4))
 else:
  r,c=divmod(i-2,3)
  xs=[0,454 if r==1 else 418,836,1254]
  a=np.array(src.crop((xs[c],418*r,xs[c+1],418*(r+1))))
  a=a[3::6,3::6]
  mask=a[:,:,2].astype(int)-a[:,:,0]<65
  im=Image.fromarray(a)
  if i!=10:im=im.quantize(palette=pal,dither=0).convert('RGB')
  else:
   # 敌人单独保留暗红和冷灰色阶。
   im.paste((16,10,14),mask=Image.fromarray(~mask))
   im=im.quantize(32,dither=0).convert('RGB')
  im.putalpha(Image.fromarray(mask))
  p.alpha_composite(im,(48-round((root-xs[c])/6),58-im.getbbox()[3]))
 poses.append(p)
# 倒地帧按原角色调色板归色，贴齐地面。
fallen=Image.open('fallen-source.png').crop((118,397,1422,640)).resize((80,15),Image.Resampling.NEAREST)
rgb=np.array(fallen,dtype=int)
fallen=fallen.quantize(palette=pal,dither=0).convert('RGBA')
fallen.putalpha(Image.fromarray(rgb[:,:,2]-rgb[:,:,0]<65))
p=blank()
p.alpha_composite(fallen,(8,43))
poses.append(p)
sheet=blank((384,192))
for i,p in enumerate(poses):sheet.paste(p,(96*(i%4),64*(i//4)))
sheet.resize((768,384),0).save('review.png')
actions={'attack':[(0,180),(2,220),(3,600),(4,240),(5,1360),(6,660),(7,740),(2,300),(0,700)],'hurt':[(8,160),(9,260),(11,360),(3,100),(0,100)],'idle':[(0,620),(1,520)]}
for name,seq in actions.items():
 d=Path(name);(d/'clean').mkdir(parents=True,exist_ok=True)
 hashes=[];frames=[];ms=[]
 for j,(k,m) in enumerate(seq):
  f=d/'clean'/('frame_%03d.png'%j);poses[k].save(f);hashes.append(hashlib.sha256(f.read_bytes()).hexdigest());ms.append(m)
  b=Image.new('RGB',(96,64),'#345165');b.paste(poses[k],mask=poses[k]);frames.append(b.resize((384,256),0))
 frames[0].save(name+'.gif',save_all=True,append_images=frames[1:],duration=ms,loop=0,disposal=2)
 s=json.load(open('breath/selection.json'));s.update(tickHz=50,ticks=[m//20 for m in ms],sourceHashes=hashes,endExclusive=len(seq),sourceIndices=list(range(len(seq))),durations_ms=ms,loopPolicy='cycle' if name=='idle' else 'oneshot',method='pixel_motion breath' if name=='idle' else 'host_image keyframes')
 json.dump(s,open(d/'selection.json','w'))
bg=Image.open('hall.png').convert('RGB').resize((320,180),Image.Resampling.BOX).quantize(64,dither=0).convert('RGB')
bg.save('hall-pixel.png')
poses[10].save('guard.png')

# 在地面的水洼中映出刀光和人物，逐行偏移模拟涟漪。
def reflect(frame,t):
 for i in range(0,21,2):
  y=154+i
  row=frame.crop((0,134-i*2,320,135-i*2))
  row=ImageChops.offset(row,round(3*math.sin(t*5+i)),0)
  frame.paste(Image.blend(frame.crop((0,y,320,y+1)),row,.26-i*.009),(0,y))

# 放大时保持像素方块，震屏只移动取景区。
def output(frame,shake=0):
 if shake:
  frame=frame.crop((4+shake,2+shake%3-1,316+shake,178+shake%3-1)).resize((320,180),0)
 pixels=frame.tobytes()
 pipe.stdin.write(pixels)
 if pipe.args[-1]=='iaido.mp4':raw.write(pixels)
 return frame

def encoder(name):
 return subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','320x180','-r','30','-i','-','-vf','scale=1280:720:flags=neighbor','-pix_fmt','yuv420p','-crf','15','-movflags','faststart',name+'.mp4'],stdin=subprocess.PIPE)

random.seed(17)
seeds=[(random.random(),random.random(),random.random()) for _ in range(100)]
def clamp(t):return min(1,max(0,t))
def stamp(p,x,y=136,a=1,color=None):
 q=p.copy() if not color else Image.new('RGBA',p.size,color)
 q.putalpha(p.getchannel('A').point(lambda v:v*clamp(a)))
 b.paste(q,(round(x)-48,round(y)-58),q)
def burst(x,y,t,life,count,speed,cols,gravity):
 if not 0<=t<life:return
 for j,(u,v,w) in enumerate(seeds[:count]):
  h=u*6.28;z=speed*(.2+v)*t
  X=x+math.cos(h)*z;Y=y+math.sin(h)*z*.68+gravity*t*t
  if Y>136 or t>life*(.4+.6*w):continue
  d.line((X,Y,X+math.cos(h)*z*.13,Y+math.sin(h)*z*.1),cols[j%len(cols)],1+int(w>.65))
movie=[];contact=Image.new('RGB',(960,540))
raw=open('movie.rgb','wb')
pipe=encoder('iaido')
for f in range(150):
 t=f/30;b=bg.copy();d=ImageDraw.Draw(b)
 for u,v,w in seeds[:45]:d.point((int(320*u+3*math.sin(t+v*8)),int((v*140-w*t*8)%140)),'#60b9bf')
 x=80+73*clamp((t-1.28)/.22)**2+84*clamp((t-1.67)/.17)
 k=next(k for k,end in zip([0,2,3,4,5,6,7,2,0],[.18,.4,1,1.25,2.6,3.25,4,4.3,6]) if t<end)
 y=136-round(3*math.sin(math.pi*clamp((t-1.66)/.21)))
 for X in [x,195]:
  if X==195 and t>2.6:continue
  d.ellipse((X-21,134,X+19,137),'#132134')
 e=poses[10]
 if t<2:stamp(e,195,136 if t>=1.5 else 136-round(math.sin(t*5)),1,'#fff1d2' if f in [45,46] else None)
 else:
  z=t-2
  for sign in [-1,1]:
   q=e.copy();yy,xx=np.indices((64,96));q.putalpha(Image.fromarray(np.where(sign*(yy-31+.58*(xx-48))>=0,np.array(e)[:,:,3],0).astype('uint8')))
   stamp(q,195+sign*22*z,136 if sign>0 else 136-22*z+55*z*z,1-z*1.45)
  burst(195,109,z,.92,96,92,['#da123a','#990d36','#ff3951'],52)
  if z<.15:d.line((165,127,225,91),'#fff4be',2)
 if .4<t<1.86:
  for j in [3,2,1]:stamp(poses[k],x-j*(2 if t<1.3 else 14),y,.15,'#70ffff')
 stamp(poses[k],x,y)
 if .45<t<1.26 or 3.84<t<4.16:
  X=x-1;Y=119 if t<1.26 else 115;r=int(3+6*abs(math.sin(t*8)))
  d.line((X-r,Y,X+r,Y),'#ff4658',2);d.line((X,Y-r,X,Y+r),'#fff4cc');d.line((X-r+2,Y,X+r-2,Y),'white')
 if 1.27<t<2.31:
  fx=blank((320,180));pen=ImageDraw.Draw(fx)
  end=round(x+48)
  for j,col in [(4,'#ee1944'),(1,'#fffcea')]:
   pen.polygon([(end-32,116),(end-8,113-j),(end+6,104),(end,114),(end-16,116+j)],col)
   pen.arc((end-123,90,end+6,122),329,475,col,j)
  # 残留细线刻在冲刺路径上。
  pen.line((75,124,end-28,116),'#c62245')
  pen.line((103,125,end-38,119),'#ff6877')
  b=Image.blend(b,ImageChops.add(b,fx.convert('RGB')),clamp((2.31-t)*1.85)*(.52 if t<1.5 else .93))
  d=ImageDraw.Draw(b)
 burst(195,109,max(.046,t-1.64),.6,68,128,['#ff4b30','#ffb844','#fffad4'],64) if t>=1.5 else None
 for start,X in [(1.3,80),(1.84,237),(4,237)]:burst(X,134,t-start,.66,36,45,['#89acae','#567587'],38)
 if f==45:b=Image.blend(b,Image.new('RGB',b.size,'#fff1dc'),.46)
 reflect(b,t)
 b=output(b,[4,-4,3,-2,2,-1,1,0][f-45] if 45<=f<53 else 0)
 if f in [0,23,35,44,48,55,66,105,132]:contact.paste(b,(len(movie)%3*320,len(movie)//3*180));movie.append(f)
pipe.stdin.close()
if pipe.wait():raise RuntimeError('居合视频编码失败')
raw.close()
contact.save('contact.png')

# 单独演示冲撞、受击、倒地和恢复，复用受击动作的帧时长。
pipe=encoder('hurt-scene')
review=Image.new('RGB',(960,360))
for f in range(75):
 t=f/30
 b=bg.copy()
 d=ImageDraw.Draw(b)
 elapsed=(f-21)*1000/30
 enemy=216-67*clamp((f-14)/7)**2+45*clamp((f-26)/14)
 x=113-24*clamp((f-21)/7)
 k=1 if f<12 else 0
 if elapsed>=0:
  for pose,ms in actions['hurt']:
   if elapsed<ms:
    k=pose
    break
   elapsed-=ms
 for X in (enemy,x):
  w=39 if X==x and k==11 else 20
  d.ellipse((X-w,134,X+w,137),'#132134')
 stamp(poses[10],enemy,136-round(4*math.sin(math.pi*clamp((f-14)/7))))
 stamp(poses[k],x,136-round(4*math.sin(math.pi*clamp((f-21)/6))),1,'#ffcfbc' if f==21 else None)
 burst(129,110,(f-20)/30,.36,48,96,['#ff5946','#ffb240','#fff5ca'],55)
 for X in (63,112):burst(X,135,(f-34)/30,.46,28,51,['#789aaf','#a2cace'],55)
 reflect(b,t)
 b=output(b,[3,-3,2,-1][f-21] if 21<=f<25 else 0)
 if f in (0,22,29,37,46,62):
  j=(0,22,29,37,46,62).index(f)
  review.paste(b,(j%3*320,j//3*180))
pipe.stdin.close()
if pipe.wait():raise RuntimeError('受击视频编码失败')
review.save('hurt-contact.png')
