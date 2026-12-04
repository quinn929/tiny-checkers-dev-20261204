import lzma,os
p=os.path.dirname(os.path.abspath(__file__))+'/p.bin'
exec(lzma.decompress(open(p,'rb').read()))
