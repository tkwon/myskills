import os,subprocess,math,random  # desk-animation engine for case-study videos
import numpy as np
from PIL import Image,ImageEnhance,ImageDraw,ImageFont
from scipy import ndimage
# Scene scripts are always laid out on a 1280x720 grid. SC sets the real output size:
# SC=1.0 -> 720p (default, ideation), SC=1.5 -> 1080p (final). Set it with `export SC=1.5` in the node script.
SC=float(os.environ.get('SC','1.0'))
W,H,FPS=round(1280*SC),round(720*SC),24
# CRF: 20 while iterating, 15 for the final render (set `export CRF=15`).
CRF=os.environ.get('CRF','20')
E=os.environ;TMP=E.get('TMP','/tmp');OUTD=E.get('OUT','.')
def dur(p):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p]).decode().strip())
def load(k):return Image.open(E[k]).convert('RGBA')
def cover(img):
    img=img.convert('RGB');s=max(W/img.width,H/img.height)
    img=img.resize((round(img.width*s),round(img.height*s)),Image.LANCZOS)
    l=(img.width-W)//2;t=(img.height-H)//2
    return img.crop((l,t,l+W,t+H))
def trim(img):
    bb=img.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox()
    return img.crop(bb) if bb else img
def comps(img,minfrac=0.004,order='rows'):
    a=np.array(img.getchannel('A'))>20
    a=ndimage.binary_closing(a,iterations=3)
    lab,n=ndimage.label(a);objs=ndimage.find_objects(lab);tot=a.size;out=[]
    for i,sl in enumerate(objs):
        m=(lab[sl]==i+1);area=int(m.sum())
        if area<minfrac*tot:continue
        y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
        crop=img.crop((x0,y0,x1,y1))
        al=np.minimum(np.array(crop.getchannel('A')),(m*255).astype('uint8'))
        crop.putalpha(Image.fromarray(al))
        out.append(((y0+y1)/2,(x0+x1)/2,area,crop))
    if order=='x':out.sort(key=lambda o:o[1])
    elif order=='area':out.sort(key=lambda o:-o[2])
    else:
        rh=img.height/3;out.sort(key=lambda o:(int(o[0]//rh),o[1]))
    return [o[3] for o in out]
def fitw(img,w):
    s=w*SC/img.width;return img.resize((max(1,round(img.width*s)),max(1,round(img.height*s))),Image.LANCZOS)
def fith(img,h):
    s=h*SC/img.height;return img.resize((max(1,round(img.width*s)),max(1,round(img.height*s))),Image.LANCZOS)
def handup(img):
    a=np.array(img.getchannel('A'))>20
    sd={'b':a[-4:,:].sum(),'t':a[:4,:].sum(),'l':a[:,:4].sum(),'r':a[:,-4:].sum()}
    s=max(sd,key=sd.get)
    return {'b':img,'t':img.rotate(180,expand=True),'l':img.rotate(90,expand=True),'r':img.rotate(-90,expand=True)}[s]
def ease(u):u=min(1,max(0,u));return u*u*(3-2*u)
def K(t,x,y,s=1,r=0,a=1):return (t,x*SC,y*SC,s,r,a)
class S:
    def __init__(s,img,kf,z=0,reveal=None,glow=None):
        s.img=img;s.kf=sorted(kf,key=lambda k:k[0]);s.z=z;s.reveal=reveal;s.glow=glow;s.cache={}
    def state(s,t):
        k=s.kf
        if t<k[0][0]:return None
        st=k[-1][1:]
        for a,b in zip(k,k[1:]):
            if a[0]<=t<b[0]:
                u=ease((t-a[0])/max(1e-6,b[0]-a[0]));st=tuple(x+(y-x)*u for x,y in zip(a[1:],b[1:]));break
        if st[4]<=0.01:return None
        return st
    def draw(s,fr,t):
        st=s.state(t)
        if not st:return
        x,y,sc,r,al=st;key=(round(sc,2),round(r))
        im=s.cache.get(key)
        if im is None:
            im=s.img
            if abs(sc-1)>0.004:im=im.resize((max(1,round(im.width*sc)),max(1,round(im.height*sc))),Image.BICUBIC)
            if abs(r)>0.5:im=im.rotate(r,resample=Image.BICUBIC,expand=True)
            if len(s.cache)<300:s.cache[key]=im
        fw,fh=im.width,im.height
        if s.reveal:
            t0,t1=s.reveal;u=min(1,max(0,(t-t0)/(t1-t0)))
            if u<=0:return
            if u<1:im=im.crop((0,0,max(1,int(fw*u)),fh))
        if s.glow:
            t0,t1,amt=s.glow
            if t0<=t<=t1:
                g=math.sin(math.pi*(t-t0)/(t1-t0))*amt
                rgb=ImageEnhance.Brightness(im.convert('RGB')).enhance(1+g);rgb.putalpha(im.getchannel('A'));im=rgb
        if al<0.999:
            im=im.copy();im.putalpha(im.getchannel('A').point(lambda v,al=al:int(v*al)))
        fr.paste(im,(int(x-fw/2),int(y-fh/2)),im)
def armext(img,length=820):
    # continue the sleeve straight down so the hand reads as an arm coming in from the screen edge
    ar=np.array(img.convert('RGBA'));al=ar[:,:,3];rows=np.where((al>200).sum(1)>0)[0];last=int(rows.max())
    cut=max(1,last-4);band=ar[max(0,cut-6):cut];reps=int(length/max(1,band.shape[0]))+1
    ext=np.concatenate([ar[:cut]]+[band]*reps,0);return Image.fromarray(ext,'RGBA'),cut
def hand(img,path,tin=0.45,tout=0.5,off=0.42,z=10):
    hh=img.height;ext,cut=armext(img);He=ext.height
    o=hh*off-hh/2+He/2;hid=H+30+He/2
    t0,x0,y0=path[0];tn,xn,yn=path[-1]
    kf=[K(t0-tin,x0,hid)]+[K(t,x,y+o) for t,x,y in path]+[K(tn+tout,xn,hid),K(tn+tout+0.02,xn,hid,1,0,0)]
    return S(ext,kf,z=z)
def carry_in(img,t,x,y,dt=0.6,**kw):
    return [K(t-dt,x,(H+img.height/2+20)/SC),K(t,x,y)]
def voice(keys,gap=0.7,lead=0.6,tail=1.0,extra=None):
    extra=extra or {};paths=[E[k] for k in keys];ds=[dur(p) for p in paths];st=[];t=lead
    for i,d in enumerate(ds):
        t+=extra.get(i,0);st.append(t);t+=d+gap
    total=t-gap+tail+extra.get('end',0)
    ins=sum([['-i',p] for p in paths],[])
    fc=';'.join(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(s*1000)}:all=1[a{i}]' for i,s in enumerate(st))
    fc+=';'+''.join(f'[a{i}]' for i in range(len(paths)))+f'amix=inputs={len(paths)}:normalize=0,apad,atrim=0:{total:.3f}[o]'
    subprocess.check_call(['ffmpeg','-v','error','-y',*ins,'-filter_complex',fc,'-map','[o]',TMP+'/vo.wav'])
    return st,ds,total
class Clip:
    def __init__(s,path,speed=1.0):
        s.d=dur(path)/speed
        s.p=subprocess.Popen(['ffmpeg','-v','error','-i',path,'-an','-vf',f'setpts=PTS/{speed},fps={FPS},scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
        s.i=-1;s.last=Image.new('RGB',(W,H));s.done=False
    def at(s,t):
        n=max(0,int(t*FPS))
        while s.i<n and not s.done:
            b=s.p.stdout.read(W*H*3)
            if len(b)<W*H*3:s.done=True;break
            s.last=Image.frombytes('RGB',(W,H),b);s.i+=1
        return s.last.copy()
def bgat(b,t):
    im=b[1];return im.at(t-b[0]) if hasattr(im,'at') else im
def render(total,bgs,sprites,out,fade=0.5):
    sprites=sorted(sprites,key=lambda s:s.z);bgs=sorted(bgs,key=lambda b:b[0])
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',TMP+'/vo.wav','-c:v','libx264','-preset','fast','-crf',CRF,'-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t',f'{total:.3f}',out],stdin=subprocess.PIPE)
    for f in range(int(total*FPS)):
        t=f/FPS;i=max(j for j,b in enumerate(bgs) if b[0]<=t) if bgs[0][0]<=t else 0
        fd=bgs[i][2] if len(bgs[i])>2 else fade
        cur=bgat(bgs[i],t)
        if i>0 and fd>0 and t-bgs[i][0]<fd:fr=Image.blend(bgat(bgs[i-1],t),cur,ease((t-bgs[i][0])/fd))
        else:fr=cur.copy()
        for s in sprites:s.draw(fr,t)
        p.stdin.write(fr.tobytes())
    p.stdin.close();p.wait()
def gray(img):
    a=np.array(img.convert('RGBA')).astype(float);return (a[:,:,:3].mean(2)*a[:,:,3]/255.)
def shift_est(a,b):
    A=np.fft.fft2(a-a.mean());B=np.fft.fft2(b-b.mean());R=A*np.conj(B);R/=np.abs(R)+1e-9
    r=np.fft.ifft2(R).real;dy,dx=np.unravel_index(np.argmax(r),r.shape)
    if dy>a.shape[0]//2:dy-=a.shape[0]
    if dx>a.shape[1]//2:dx-=a.shape[1]
    return int(dy),int(dx)
def patch(target,src,boxes,feather=3):
    t=np.array(target.convert('RGBA')).astype(float);sr=np.array(src.convert('RGBA')).astype(float)
    dy,dx=shift_est(gray(target),gray(src));sr=np.roll(sr,(dy,dx),axis=(0,1))
    m=np.zeros(t.shape[:2])
    for (x0,y0,x1,y1) in boxes:m[max(0,y0):y1,max(0,x0):x1]=1
    if feather:m=ndimage.gaussian_filter(m,feather)
    m=m[:,:,None];out=t.copy();out[:,:,:3]=t[:,:,:3]*(1-m)+sr[:,:,:3]*m
    print('patch shift',dy,dx,'boxes',boxes)
    return Image.fromarray(out.clip(0,255).astype('uint8'),'RGBA')
def ink(img):
    a=np.array(img.convert('RGBA')).astype(int);r,g,b,al=a[:,:,0],a[:,:,1],a[:,:,2],a[:,:,3]
    return (al>200)&((r+g+b)<330)&(b>r+15)
def arrow_boxes(img,y0=None,y1=None):
    k=ink(img);h,w=k.shape
    if y0 is None:
        rows=k.sum(1);hi=np.where(rows>0.5*rows.max())[0];y0,y1=max(0,hi.min()-15),min(h,hi.max()+15)
    sub=k[y0:y1];boxes=[];run=[]
    for x in range(w):
        ys=np.where(sub[:,x])[0]
        thin=len(ys)>0 and (ys.max()-ys.min())<24
        if thin:run.append((x,ys.min()+y0,ys.max()+y0))
        else:
            if len(run)>=14:
                xs=[r[0] for r in run];ya=min(r[1] for r in run);yb=max(r[2] for r in run)
                boxes.append((int(xs[0])+1,int(ya)-8,int(xs[-1])-1,int(yb)+9))
            run=[]
    print('arrow band',y0,y1,'boxes',boxes)
    return boxes
def padsprite(img,ref,w=760):
    bb=ref.getchannel('A').point(lambda v:255 if v>20 else 0).getbbox();return fitw(img.crop(bb),w)
def comp(bg,sp,x=640,y=370):
    x*=SC;y*=SC;fr=bg.copy();fr.paste(sp,(int(x-sp.width/2),int(y-sp.height/2)),sp);return fr
def framecut(img):
    a=np.array(img.convert('RGB')).astype(int);lum=a.mean(2)
    d=lum<120;d=ndimage.binary_opening(d,iterations=1)
    lab,n=ndimage.label(d);sz=ndimage.sum(d,lab,range(1,n+1));k=int(np.argmax(sz))
    sl=ndimage.find_objects(lab)[k];y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
    print('frame bbox',x0,y0,x1,y1)
    return img.convert('RGBA').crop((x0+2,y0+2,x1-2,y1-2))
def font(sz,bold=True):
    for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        try:return ImageFont.truetype(f,sz)
        except Exception:pass
    try:return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',sz)
    except Exception:return ImageFont.load_default()
def textimg(txt,sz,fill=(11,42,85),pad=20,bg=None):
    sz=int(round(sz*SC));pad=int(round(pad*SC));f=font(sz);d=ImageDraw.Draw(Image.new('RGBA',(10,10)));bb=d.textbbox((0,0),txt,font=f)
    im=Image.new('RGBA',(bb[2]-bb[0]+2*pad,bb[3]-bb[1]+2*pad),bg or (0,0,0,0))
    ImageDraw.Draw(im).text((pad-bb[0],pad-bb[1]),txt,font=f,fill=fill);return im
def stampimg(txt='APPROVED'):
    im=textimg(txt,44,fill=(30,60,140,235),pad=14)
    d=ImageDraw.Draw(im);d.rectangle((3,3,im.width-4,im.height-4),outline=(30,60,140,235),width=int(5*SC))
    return im.rotate(12,expand=True,resample=Image.BICUBIC)
def screen_on(tablet,shot):
    t=np.array(tablet.convert('RGBA')).astype(int)
    g=(t[:,:,1]>140)&(t[:,:,0]<120)&(t[:,:,2]<120)&(t[:,:,3]>200)
    ys,xs=np.where(g)
    if len(xs)<100:return tablet
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    im=tablet.copy();im.paste(shot.convert('RGB').resize((x1-x0+1,y1-y0+1),Image.LANCZOS),(x0,y0));return im

def stages(m,p,fracs,corner=(0.24,0.70)):
    """Build-up stages of a finished drawing m on its blank page p (aligned automatically).
    fracs: 0 = blank, 'small' = one compact cluster in the bottom-left corner (Veo end frame),
    0<f<1 = that share of the ink revealed, growing from the corner with a ragged edge, 1 = finished."""
    t=np.array(m.convert('RGBA')).astype(float);sr=np.array(p.convert('RGBA')).astype(float)
    dy,dx=shift_est(gray(m),gray(p));sr=np.roll(sr,(dy,dx),axis=(0,1))
    diff=np.abs(t[:,:,:3].mean(2)-sr[:,:,:3].mean(2));k=(diff>28)&(t[:,:,3]>200)
    g=ndimage.binary_dilation(k,iterations=3);lab,n=ndimage.label(g)
    ys,xs=np.where(k);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    yy,xx=np.mgrid[0:k.shape[0],0:k.shape[1]];U=(xx-x0)/(x1-x0+1);V=(yy-y0)/(y1-y0+1)
    rng=np.random.default_rng(5);nz=ndimage.gaussian_filter(rng.standard_normal(k.shape),40);nz=nz/nz.std()*0.16
    score=U+(1-V)+nz
    cs=np.concatenate([[9.0],ndimage.mean(score,lab,range(1,n+1))]);sz=ndimage.sum(k,lab,range(1,n+1))
    ps=cs[lab];big=np.isin(lab,1+np.where(sz>0.05*k.sum())[0])
    tile=ndimage.grey_closing(np.where(big,score,9.0),size=(15,15));ps[big]=np.minimum(score,tile)[big]
    inc=(U<corner[0])&(V>corner[1])
    cu=np.concatenate([[9.0],ndimage.mean(U,lab,range(1,n+1))]);cv=np.concatenate([[0.0],ndimage.mean(V,lab,range(1,n+1))])
    cm=g&(((cu[lab]<corner[0])&(cv[lab]>corner[1])&~big)|(big&inc))
    vals=np.sort(ps[k]);out=[]
    for f in fracs:
        if f=='small':rv=cm
        elif f>=1:out.append(m.copy());continue
        elif f<=0:rv=np.zeros(k.shape,bool)
        else:rv=cm|(g&(ps<=vals[int(f*(len(vals)-1))]))
        mm=ndimage.gaussian_filter(rv.astype(float),1.0)[:,:,None]
        o=t.copy();o[:,:,:3]=sr[:,:,:3]*(1-mm)+t[:,:,:3]*mm
        out.append(Image.fromarray(o.clip(0,255).astype('uint8'),'RGBA'))
    return out
