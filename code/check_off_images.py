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

# Paths and request limits
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / 'data/audit2'
RAW_DIR = ROOT / 'data/raw'
HEADERS = {'User-Agent': 'DA401CapstoneFeasibilityAudit/1.0 (academic product-data audit)'}

# Check image accessibility
sample = pd.read_csv(OUTPUT_DIR / 'image_check_sample.csv', dtype={'code': str})
results = []
for (image_index, row) in enumerate(sample.to_dict('records')):
    check_result = dict(
        row,
        checked_utc=datetime.now(timezone.utc).isoformat(),
        status='not_checked',
        http_status=None,
        width=None,
        height=None,
        image_decoded=False
    )
    try:
        assert urlparse(row['image_url']).hostname in {'images.openfoodfacts.org', 'static.openfoodfacts.org'}
        response = urlopen(Request(row['image_url'], headers=HEADERS), timeout=20)
        check_result['http_status'] = response.status
        check_result['content_type'] = response.headers.get('Content-Type', '')
        if response.status == 200:
            content = response.read(8 * 1024 * 1024 + 1)
            if len(content) > 8 * 1024 * 1024:
                raise ValueError('image_exceeds_8MB_limit')
            image = Image.open(BytesIO(content))
            image.load()
            check_result.update(
                width=image.width,
                height=image.height,
                image_decoded=True,
                status='accessible_decodable'
            )
        else:
            check_result['status'] = 'http_non_200'
        response.close()
    except Exception as exc:
        check_result['status'] = 'request_or_decode_failed'
        if isinstance(exc, HTTPError):
            check_result['http_status'] = exc.code
            check_result['status'] = 'http_non_200'
        check_result['error'] = str(exc)[:250]
    results.append(check_result)
    pd.DataFrame(results).to_csv(OUTPUT_DIR / 'image_check_results.csv', index=False)
    if (image_index + 1) % 10 == 0:
        print(f'Checked {image_index + 1}/{len(sample)} images', flush=True)
    time.sleep(1)
# One deterministic product per assigned market/category, with selected fields only.

# Probe current API metadata separately from snapshot data
probe = sample.groupby(['validation_market', 'category'], sort=True).head(1)
api = []
for row in probe.to_dict('records'):
    check_result = {
        'code': row['code'],
        'validation_market': row['validation_market'],
        'category': row['category'],
        'checked_utc': datetime.now(timezone.utc).isoformat()
    }
    try:
        params = urlencode({'fields': 'code,nutriscore_grade,nutriscore_version,nutriscore,labels_tags,tags_sources,images,selected_images,nutrition_data_per,nutrition_data_prepared_per,last_modified_t'})
        with urlopen(
            Request(
                f"https://world.openfoodfacts.org/api/v2/product/{row['code']}.json?{params}",
                headers=HEADERS
            ),
            timeout=20
        ) as response:
            check_result['http_status'] = response.status
            payload = json.load(response)
        (RAW_DIR / f"api_probe_{row['code']}.json").write_text(json.dumps(payload, ensure_ascii=False))
        product_metadata = payload.get('product', {})
        check_result.update(
            product_found=payload.get('status') == 1,
            fields='|'.join(product_metadata),
            grade=product_metadata.get('nutriscore_grade'),
            version=product_metadata.get('nutriscore_version'),
            nutriscore_keys='|'.join(product_metadata.get('nutriscore', {})),
            tags_sources_present='tags_sources' in product_metadata,
            nutrition_data_per=product_metadata.get('nutrition_data_per'),
            selected_images_present='selected_images' in product_metadata
        )
    except Exception as exc:
        check_result['error'] = str(exc)[:250]
        if isinstance(exc, HTTPError):
            check_result['http_status'] = exc.code
    api.append(check_result)
    pd.DataFrame(api).to_csv(OUTPUT_DIR / 'api_provenance_probe.csv', index=False)
    if check_result.get('http_status') == 429:
        print('API rate limit reached; stopping probe.', flush=True)
        break
    time.sleep(1)
