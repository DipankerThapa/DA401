"""Rate-limited technical image checks and a small live API provenance probe.

Does not rate claim visibility. Results describe the check date, not the dump date.
"""
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import time
from urllib.parse import urlparse, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import pandas as pd
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/audit2'
RAW=ROOT/'data/raw'
HEADERS={'User-Agent':'DA401CapstoneFeasibilityAudit/1.0 (academic product-data audit)'}
sample=pd.read_csv(OUT/'image_check_sample.csv',dtype={'code':str})
results=[]
for i,row in enumerate(sample.to_dict('records')):
    rec=dict(row,checked_utc=datetime.now(timezone.utc).isoformat(),status='not_checked',
             http_status=None,width=None,height=None,image_decoded=False)
    try:
        assert urlparse(row['image_url']).hostname in {'images.openfoodfacts.org','static.openfoodfacts.org'}
        r=urlopen(Request(row['image_url'],headers=HEADERS),timeout=20)
        rec['http_status']=r.status
        rec['content_type']=r.headers.get('Content-Type','')
        if r.status==200:
            content=r.read(8*1024*1024+1)
            if len(content)>8*1024*1024:
                raise ValueError('image_exceeds_8MB_limit')
            image=Image.open(BytesIO(content))
            image.load()
            rec.update(width=image.width,height=image.height,image_decoded=True,status='accessible_decodable')
        else:
            rec['status']='http_non_200'
        r.close()
    except Exception as exc:
        rec['status']='request_or_decode_failed'
        if isinstance(exc,HTTPError):
            rec['http_status']=exc.code
            rec['status']='http_non_200'
        rec['error']=str(exc)[:250]
    results.append(rec)
    pd.DataFrame(results).to_csv(OUT/'image_check_results.csv',index=False)
    if (i+1)%10==0:
        print(f'Checked {i+1}/{len(sample)} images',flush=True)
    time.sleep(1)

# One deterministic product per assigned market/category, with selected fields only.
probe=sample.groupby(['validation_market','category'],sort=True).head(1)
api=[]
for row in probe.to_dict('records'):
    rec={'code':row['code'],'validation_market':row['validation_market'],'category':row['category'],
         'checked_utc':datetime.now(timezone.utc).isoformat()}
    try:
        params=urlencode({'fields':'code,nutriscore_grade,nutriscore_version,nutriscore,labels_tags,tags_sources,images,selected_images,nutrition_data_per,nutrition_data_prepared_per,last_modified_t'})
        with urlopen(Request(f"https://world.openfoodfacts.org/api/v2/product/{row['code']}.json?{params}",headers=HEADERS),timeout=20) as r:
            rec['http_status']=r.status
            payload=json.load(r)
        (RAW/f"api_probe_{row['code']}.json").write_text(json.dumps(payload,ensure_ascii=False))
        p=payload.get('product',{})
        rec.update(product_found=payload.get('status')==1,fields='|'.join(p),
                   grade=p.get('nutriscore_grade'),version=p.get('nutriscore_version'),
                   nutriscore_keys='|'.join(p.get('nutriscore',{})),
                   tags_sources_present='tags_sources' in p,
                   nutrition_data_per=p.get('nutrition_data_per'),
                   selected_images_present='selected_images' in p)
    except Exception as exc:
        rec['error']=str(exc)[:250]
        if isinstance(exc,HTTPError):
            rec['http_status']=exc.code
    api.append(rec)
    pd.DataFrame(api).to_csv(OUT/'api_provenance_probe.csv',index=False)
    if rec.get('http_status')==429:
        print('API rate limit reached; stopping probe.',flush=True)
        break
    time.sleep(1)
# Human reviewers assess package cues separately.
