from pathlib import Path
from PIL import Image
import json,numpy as np
s=[]
for p in Path('.').glob('*/*/game/animation.json'):
 d=p.parents[1];a=json.loads(p.read_text());frames=sorted((d/'clean').glob('*.png'))
 assert a['durationsMs']==json.loads((d/'selection.json').read_text())['durations_ms']
 assert len(frames)==a['frameCount']
 page=a['fallback']['pages'][0];atlas=Image.open(p.parent/page['file']).convert('RGBA')
 for j,f in enumerate(frames):
  q=Image.open(f);x=j%page['columns']*128;y=j//page['columns']*96
  assert q.size==(128,96) and set(q.getchannel('A').get_flattened_data())=={0,255}
  for frame in [atlas.crop((x,y,x+128,y+96)),Image.open(d/'sheet.png').crop((128*j,0,128*j+128,96))]:
   assert np.array_equal(np.array(q.convert('RGBa')),np.array(frame.convert('RGBa'))),f
 s.append((str(d),len(frames),sum(a['durationsMs']),[c for c in a['qa']['checks'] if c['status'] in ['warn','fail']]))
print(len(s),sum(i[1] for i in s),[i for i in s if i[3]])
Path('qa.json').write_text(json.dumps(s,ensure_ascii=False,indent=2))
