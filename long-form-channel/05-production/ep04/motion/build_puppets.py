"""Split the approved A-pose artwork into jointed 2D components.
The source artwork is in design/. Outputs are reusable transparent PNG layers.
"""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np,json
P=Path(__file__).resolve().parents[1]; out=P/'puppets';out.mkdir(exist_ok=True)
# Polygons overlap at joints so adjacent layers remain covered when rotated.
actors={
'man':{'source':'man_full.png','center':683,'bottom':760,'parts':{
'head':([(600,0),(770,0),(775,190),(742,207),(620,207),(595,190)],(683,188)),
'body':([(595,171),(624,151),(745,151),(784,180),(790,424),(770,455),(595,455),(580,425)],(683,425)),
'upper_l':([(594,182),(628,189),(621,276),(550,345),(505,322),(550,250)],(606,213)),
'lower_l':([(509,303),(558,323),(516,389),(487,453),(438,465),(439,407)],(532,324)),
'upper_r':([(738,189),(777,182),(818,248),(861,310),(821,344),(748,275)],(761,213)),
'lower_r':([(814,322),(860,302),(932,405),(938,462),(884,462),(852,393)],(842,324)),
'leg_l':([(603,414),(690,410),(700,520),(666,605),(672,760),(548,768),(572,600)],(641,432)),
'leg_r':([(689,410),(762,414),(792,600),(830,768),(708,768),(702,603),(675,520)],(726,432))}},
'woman':{'source':'woman_full.png','center':688,'bottom':760,'parts':{
'head':([(605,0),(775,0),(779,190),(745,215),(630,215),(600,187)],(688,190)),
'body':([(590,176),(625,160),(755,160),(790,176),(800,431),(760,459),(603,459),(575,430)],(688,425)),
'upper_l':([(590,188),(623,192),(617,290),(550,350),(505,329),(550,245)],(602,215)),
'lower_l':([(507,313),(560,330),(505,391),(477,447),(425,450),(435,394)],(530,330)),
'upper_r':([(748,193),(785,189),(832,249),(880,326),(830,350),(755,288)],(775,215)),
'lower_r':([(827,329),(878,313),(951,390),(958,448),(906,450),(876,394)],(856,330)),
'leg_l':([(590,415),(688,412),(700,511),(620,640),(544,767),(470,768),(539,570)],(641,432)),
'leg_r':([(688,412),(785,415),(836,570),(910,768),(825,768),(750,640),(675,510)],(735,432))}}}
manifest={}
for name,spec in actors.items():
 im=Image.open(P/'design'/spec['source']).convert('RGBA');arr=np.array(im);r,g,b=[arr[:,:,i].astype('int16') for i in range(3)];alpha=np.clip((g-np.maximum(r,b)-40)/90,0,1);arr[:,:,3]=(255*(1-alpha)).astype('uint8');im=Image.fromarray(arr)
 manifest[name]={'center':spec['center'],'bottom':spec['bottom'],'parts':{}}
 for part,(poly,pivot) in spec['parts'].items():
  mask=Image.new('L',im.size);ImageDraw.Draw(mask).polygon(poly,fill=255);im2=Image.new('RGBA',im.size);im2.paste(im,(0,0),mask)
  bbox=im2.getbbox()
  if bbox is None:raise ValueError(name+' '+part)
  im2.crop(bbox).save(out/f'{name}_{part}.png')
  manifest[name]['parts'][part]={'file':f'{name}_{part}.png','bbox':bbox,'pivot':pivot}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('built',sum(len(v['parts']) for v in manifest.values()),'layers')
