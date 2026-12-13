from pathlib import Path
import json,math
from PIL import Image
import numpy as np
import soundfile as sf

A=Path('src/main/resources/assets/dotopia')
def write(p,data):
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def blade(n,t):
 im=Image.new('RGBA',(32,32))
 for x in range(32):
  for y in range(32):
   u=x-y+31
   v=x+y-31
   w=abs(v)
   c=None
   if 3<=u<=19 and w<=3:
    c='393850' if w>=2 else ('887ca3' if (u//3)%2 else '56516e')
   if max(abs(u-4),w)<=3:
    c='373850' if max(abs(u-4),w)==3 else 'b7eaff' if v<=0 else '7caacb'
   if 17<=u<=60 and w<=min(4,61-u):
    c='42445c'
    if w<=2 and u<59:
     c=['eef2ff','ffffff','dbf9ff','9bcbdc','87b3ce'][v+2]
     if u in (22,23,34,35,46,47):c='d5d6f1' if v<=0 else '89adc7'
     for i,k in enumerate((26,38,50)):
      q=u-k
      if i<n and abs(q)<=3:
       c=['82ffff','45f5ff','30eaff','16d7f6','22bada'][v+2]
       if ((t-3*i)%16)<4 and abs(q)<2:c='afffff' if v<0 else '56ffff'
     if abs(u-4*t)<2:c='ffffff' if v<=0 else 'c2fbff'
    if w==3 and u<58 and any(abs(u-k)<4 for k in (26,38,50)[:n]):c='347995'
   if 13<=u<=18 and w<=9:
    c='38364f' if u in (13,18) or w==9 else ('8277a1' if u>=16 else '56516e')
   if 7<=w<=10 and 15<=u<=19:
    c='45415f' if u in (15,19) or w==10 else 'cdb5ef'
   if w+abs(u-16)<=4:
    c=['ceffff' if n==3 else 'e2ceff','5eefff' if n==3 else 'bca6df','796b9b','433f5e','38374d'][w+abs(u-16)]
   if c:im.putpixel((x,y),tuple(bytes.fromhex(c))+(255,))
 return im
frames=[]
preview=Image.new('RGB',(896,224),'#1c1c1c')
for n in range(4):
 strip=Image.new('RGBA',(32,512))
 for t in range(16):
  im=blade(n,t)
  strip.paste(im,(0,t*32))
  bg=Image.new('RGB',(32,32),'#1c1c1c')
  bg.paste(im,(0,0),im)
  frames.append(bg.resize((256,256),0))
  if t==1:preview.paste(bg.resize((224,224),0),(224*n,0))
 strip.save(A/f'textures/item/dotium_sword_{n}.png')
 if n:
  mask=Image.new('RGBA',strip.size)
  for y in range(strip.height):
   for x in range(32):
    u=x-y%32+31
    v=x+y%32-31
    if abs(v)<=2 and any(abs(u-k)<=3 for k in (26,38,50)[:n]):
     mask.putpixel((x,y),strip.getpixel((x,y)))
  mask.save(A/f'textures/item/dotium_lit_{n}.png')
  write(A/f'textures/item/dotium_lit_{n}.png.mcmeta',{'animation':{'frametime':2,'interpolate':True}})
  write(A/f'models/item/dotium_sword_{n}.json',{'parent':'minecraft:item/handheld','textures':{'layer0':f'dotopia:item/dotium_sword_{n}','layer1':f'dotopia:item/dotium_lit_{n}'}})
out=Path('build/dotium-preview')
out.mkdir(exist_ok=True,parents=True)
preview.save(out/'cargas.png')
frames[0].save(out/'cargas.gif',save_all=True,append_images=frames[1:],loop=0,duration=75)

def particle(name,size,fn):
 im=Image.new('RGBA',(size,size))
 for i in range(size):
  for j in range(size):
   x,y=((v+.5)*2/size-1 for v in (i,j))
   im.putpixel((i,j),fn(x,y))
 p=A/f'textures/particle/{name}.png'
 p.parent.mkdir(parents=True,exist_ok=True)
 im.save(p)
def wave(x,y):
 r=math.hypot(x,y)
 a=math.atan2(y,x)
 d=.92-r
 s=(a*6/math.pi)%1
 if abs(d)<.013:return (219,255,255,255)
 if abs(d)<.036:return (72,246,255,224)
 if .065<d<.082 and s<.76:return (94,218,255,200)
 if abs(d-.13-.08*s)<.018 and s<.6:return (126,164,255,185)
 if .12<d<.4 and abs(s-.82)<.046*(.4-d)/.28:return (133,247,255,191)
 return (24,212,255,int(135*math.exp(-abs(d)*12)))
def shard(x,y):
 d=abs(y)*6.8+abs(x-.44)*2.5
 if d<.55:return (245,255,255,255)
 if abs(y)<.115*(x+1) and x<.67-abs(y):return (62,238,255,int(135*(x+1)))
 return (39,201,255,int(114*math.exp(-1.65*d)))
def spark(x,y):
 d=min(abs(x),abs(y))*5+max(abs(x),abs(y))
 return (232,255,255,255) if d<.56 else (86,237,255,210) if d<1 else (46,200,255,int(110*math.exp(-4*math.hypot(x,y))))
particle('dotium_wave',128,wave)
particle('dotium_shard',32,shard)
particle('dotium_glint',16,spark)
for name,tex in [('wave',['wave','shard','glint']),('glint',['glint']),('shard',['shard'])]:
 write(A/f'particles/dotium_{name}.json',{'textures':['dotopia:dotium_'+s for s in tex]})

sounds=json.loads((A/'sounds.json').read_text())
sr=44100
rng=np.random.default_rng(9442)
for name,length in [('charge',.56),('pulse',1.04)]:
 t=np.arange(int(length*sr))/sr
 def tone(hz,decay):return np.sin(2*np.pi*hz*t)*np.exp(-decay*t)
 noise=rng.normal(size=t.shape)
 def blur(n):return np.convolve(noise,np.ones(n)/np.sqrt(n),'same')
 if name=='charge':
  s=tone(784,9)+.34*tone(1571,12)+.19*tone(2350,17)+.22*tone(1175,7)+.09*blur(9)*np.exp(-65*t)
 else:
  phase=2*np.pi*(54*t+6.5*(1-np.exp(-26*t)))
  s=np.sin(phase)*np.exp(-9*t)+.48*np.sin(2*phase)*np.exp(-12*t)
  s+=(blur(19)-blur(90)*.43)*(.12+2*t)*np.exp(-8*t)+.1*blur(4)*np.exp(-19*t)
  s+=.11*tone(392,5)+.09*tone(786,6)+.055*tone(1175,6)
  s+=.19*np.roll(s,6500)+.08*np.roll(s,11400)
 s*=np.minimum(1,t/.004)*np.minimum(1,(length-t)/.055)
 path=A/f'sounds/item/dotium_{name}.ogg'
 path.parent.mkdir(exist_ok=True,parents=True)
 sf.write(path,s*.87/max(abs(s)),sr,subtype='VORBIS')
 sounds['item.dotium.'+name]={'subtitle':'subtitles.dotopia.dotium.'+name,'sounds':['dotopia:item/dotium_'+name]}
write(A/'sounds.json',sounds)
