import sys
sys.dont_write_bytecode=True
sys.path.insert(0,".")
from PIL import Image, ImageDraw
import emoji_rosto as R
ESC=8; cel=18*ESC//2*2
n=71; cols=12; rows=(n+cols-1)//cols
folha=Image.new("RGBA",(cols*cel,rows*cel+0),(40,42,56,255))
d=ImageDraw.Draw(folha)
for i in range(n):
    im=R.rosto(R.CARINHAS[i]).resize((14*ESC,14*ESC),Image.NEAREST)
    x,y=(i%cols)*cel+(cel-14*ESC)//2,(i//cols)*cel+(cel-14*ESC)//2
    folha.alpha_composite(im,(x,y))
    d.text(((i%cols)*cel+3,(i//cols)*cel+2),str(i),fill=(200,200,220,255))
folha.save(r"C:\Users\Desktop\AppData\Local\Temp\claude\819fd4ae449e05fe\3f2027a1-80c3-4a47-bbe5-88f2127b0d9a\scratchpad\rostos.png")
