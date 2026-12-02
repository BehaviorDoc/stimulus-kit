# Creates the sample photos the photo-library test uploads.
from PIL import Image, ImageDraw
import os
os.makedirs('tests/img',exist_ok=True);os.makedirs('tests/shots',exist_ok=True)
for name,col in [('dog1',(180,120,60)),('dog2',(90,60,30)),('mom',(200,80,120)),('slime',(60,200,90))]:
    im=Image.new('RGB',(2400,1800),(240,240,240));d=ImageDraw.Draw(im);d.ellipse([500,300,1900,1500],fill=col);d.text((60,60),name,fill=(0,0,0));im.save(f'tests/img/{name}.jpg',quality=92)
