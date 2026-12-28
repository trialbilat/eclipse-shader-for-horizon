import sys; from PIL import Image
o=sys.argv[1]; n=sys.argv[2].split(','); c=int(sys.argv[3]) if len(sys.argv)>3 else 3
im=[Image.open(f'out/{x}.png') for x in n]; w,h=im[0].size; r=(len(im)+c-1)//c; S=Image.new('RGB',(w*c,h*r))
for i,m in enumerate(im): S.paste(m,(i%c*w,i//c*h))
S.save(o)
