import sys
from PIL import Image
fs=sys.argv[2:]; out=sys.argv[1]
s=Image.new('RGB',(1440,480*((len(fs)+1)//2)),'white')
for i,f in enumerate(fs):
  im=Image.open(f).convert('RGB'); im.thumbnail((720,480)); s.paste(im,((i%2)*720,(i//2)*480))
s.save(out)
