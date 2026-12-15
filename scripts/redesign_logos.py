"""Use vector versions of the existing company marks without changing their layout."""
import json
import shutil


def apply_company_logos(soup, root, out):
    source = root / 'source/redesign-company-logos'
    metadata = json.loads((source / 'sources.json').read_text())
    replacements = {item['original_local_path']: 'assets/company/' + item['file']
                    for item in metadata['assets']}
    images = [image for image in soup.select('img') if image.get('src') in replacements]
    assert len(images) == 8  # Desktop header, mobile header/menu and both footer instances.
    for image in images:
        assert image['src'] in replacements
        for attribute in ['src', 'data-src']:
            if image.get(attribute) in replacements:
                image[attribute] = replacements[image[attribute]]
    soup.body['class'].append('rd-v11')
    shutil.copytree(source, out / 'assets/company')
    return {'images_replaced': len(images), 'source_to_vector': replacements,
            'canvas': [190, 44], 'colors': ['#e97018', '#fffefe'],
            'format': 'SVG paths, no embedded raster images',
            'layout': 'existing CSS and image attributes preserved'}
