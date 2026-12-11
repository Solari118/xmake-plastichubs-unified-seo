"""Inspect actual OOXML images/tables/links; a declared PASS is insufficient."""
from collections import Counter
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile
import hashlib
import xml.etree.ElementTree as ET
from .core import require

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P = 'http://schemas.openxmlformats.org/package/2006/relationships'


def inspect_docx(path, expected):
    try:
        with ZipFile(path) as archive:
            require(archive.testzip() is None, 'DOCX corrupt package member')
            document = ET.fromstring(archive.read('word/document.xml'))
            relationships = ET.fromstring(archive.read('word/_rels/document.xml.rels'))
            rels = {r.attrib['Id']: r.attrib for r in relationships.findall('{'+P+'}Relationship')}
            images = []
            for blip in document.iter('{'+A+'}blip'):
                item = rels.get(blip.attrib.get('{'+R+'}embed'), {})
                require(item.get('Target') and item.get('TargetMode') != 'External', 'DOCX body image not embedded')
                target = PurePosixPath('word') / item['Target']
                require('..' not in target.parts, 'DOCX image relationship escapes package')
                images.append(hashlib.sha256(archive.read(str(target))).hexdigest())
            required = Counter(expected.get('image_sha256', []))
            require(Counter(images) >= required, 'DOCX missing required body image pixels or placements')
            remaining = iter(images)
            for required_hash in expected.get('image_sha256', []):
                require(any(actual == required_hash for actual in remaining), 'DOCX body images are in the wrong order')
            require(len(images) >= expected.get('body_image_count', 0), 'DOCX body image count incomplete')
            tables = len(list(document.iter('{'+W+'}tbl')))
            require(tables >= expected.get('table_count', 0), 'DOCX required tables missing')
            used_links = {n.attrib.get('{'+R+'}id') for n in document.iter('{'+W+'}hyperlink')}
            links = {rels[r]['Target'] for r in used_links if r in rels and rels[r].get('TargetMode') == 'External'}
            require(set(expected.get('hyperlink_targets', [])) <= links, 'DOCX required clickable links missing')
            text = ''.join(n.text or '' for n in document.iter('{'+W+'}t'))
            for quote in expected.get('text_quotes', []):
                require(quote in text, 'DOCX required article wording missing')
            return {'body_images': len(images), 'tables': tables, 'hyperlink_targets': sorted(links)}
    except (BadZipFile, KeyError, ET.ParseError) as exc:
        raise ValueError('DOCX payload unreadable: '+str(exc)) from exc


def inspect_image_package(path, expected_hashes):
    """Hash streamed archive members, including duplicates if required."""
    observed = Counter()
    try:
        with ZipFile(path) as archive:
            require(sum(row.file_size for row in archive.infolist()) <= 512_000_000, 'image package uncompressed size limit exceeded')
            for row in archive.infolist():
                if row.is_dir():
                    continue
                checksum = hashlib.sha256()
                with archive.open(row) as stream:
                    for block in iter(lambda: stream.read(1_048_576), b''):
                        checksum.update(block)
                observed[checksum.hexdigest()] += 1
        require(observed >= Counter(expected_hashes), 'image package missing required original pixels')
    except BadZipFile as exc:
        raise ValueError('image package unreadable') from exc
