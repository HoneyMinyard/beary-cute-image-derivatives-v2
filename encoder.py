#!/usr/bin/env python3
"""Generate public image derivatives only; never reads Google credentials or private tabs."""
from __future__ import annotations
import hashlib
import io
import json
import os
import re
from pathlib import Path
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from PIL import Image, ImageOps

OWNER = 'HoneyMinyard'
REPO = 'TBC-Images-Dump'
CATALOG = 'https://thebearycuteph.pages.dev/api/catalog'
MAX_DOWNLOAD = 20 * 1024 * 1024
MAX_PIXELS = 24_000_000
SIZES = (320, 640, 1280)
QUALITY = {320: 85, 640: 90, 1280: 95}
ENCODING = 'webp-v2'
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def canonical_url(value: str) -> str | None:
    """Normalize only the original public image repository, without changing path spelling."""
    try:
        u = urllib.parse.urlsplit(value)
        if u.scheme != 'https' or u.username or u.password or u.port or u.fragment:
            return None
        pieces = u.path.split('/')
        if u.hostname == 'github.com':
            if len(pieces) < 6 or pieces[1:3] != [OWNER, REPO] or pieces[3] not in ('blob', 'raw'):
                return None
            tail = pieces[4:]
        elif u.hostname == 'raw.githubusercontent.com':
            if len(pieces) < 5 or pieces[1:3] != [OWNER, REPO]:
                return None
            tail = pieces[3:]
        else:
            return None
        if tail[:3] == ['refs', 'heads', 'main']:
            tail = tail[3:]
        elif tail[:1] == ['main']:
            tail = tail[1:]
        else:
            return None
        if not tail:
            return None
        if any(re.search(r'%(?![0-9A-Fa-f]{2})', x) for x in tail):
            return None
        decoded = [urllib.parse.unquote(x, errors='strict') for x in tail]
        if any(not x or x in ('.', '..') or '/' in x or '\\' in x or any(ord(c) < 32 for c in x) for x in decoded):
            return None
        path = '/'.join(urllib.parse.quote(x, safe="-_.!~*'()") for x in decoded)
        return f'https://raw.githubusercontent.com/{OWNER}/{REPO}/refs/heads/main/{path}'
    except (TypeError, ValueError):
        return None


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        original = canonical_url(req.full_url)
        destination = canonical_url(newurl)
        if not destination or destination != original:
            raise ValueError('Image redirect is outside the supported original path')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_bytes(url: str, headers=None, *, image=False):
    if image and canonical_url(url) != url:
        raise ValueError('Noncanonical image source')
    opener = urllib.request.build_opener(SafeRedirect() if image else urllib.request.HTTPRedirectHandler())
    req = urllib.request.Request(url, headers={'User-Agent': 'BearyCute-Derivatives/2.0', **(headers or {})})
    try:
        with opener.open(req, timeout=40) as response:
            if not image and response.url != CATALOG:
                raise ValueError('Unexpected catalogue redirect')
            announced = response.headers.get('Content-Length')
            if announced and int(announced) > MAX_DOWNLOAD:
                raise ValueError('Download too large')
            body = response.read(MAX_DOWNLOAD + 1)
            if len(body) > MAX_DOWNLOAD:
                raise ValueError('Download too large')
            return body, response.headers
    except urllib.error.HTTPError as err:
        if image and err.code == 304:
            return None, err.headers
        raise


def load_json(path, default):
    if not path.exists():
        return default
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError('Expected a JSON object')
    return value


def atomic_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf8') as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
        temporary = handle.name
    os.replace(temporary, path)


def derivatives(data: bytes, output: Path, *, source_url=None):
    # Only a canonical, public original WebP may serve as a full-size manifest candidate.
    if source_url is not None and canonical_url(source_url) != source_url:
        raise ValueError('Noncanonical source URL')
    sha = hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as opened:
        if opened.width * opened.height > MAX_PIXELS or getattr(opened, 'n_frames', 1) != 1:
            raise ValueError('Unsupported dimensions or animated source')
        if opened.format not in ('PNG', 'JPEG', 'WEBP'):
            raise ValueError('Unsupported source format')
        icc = opened.info.get('icc_profile')
        gamma = opened.info.get('gamma')
        if not icc and gamma is not None and abs(float(gamma) - 0.45455) > 0.01:
            raise ValueError('Nonstandard unprofiled gamma: preserve original as fallback')
        if icc and opened.mode not in ('RGB', 'RGBA', 'P'):
            raise ValueError('Unsupported profiled color model: preserve original as fallback')
        # EXIF orientation is baked into display pixels; ICC color metadata is retained.
        image = ImageOps.exif_transpose(opened)
        if image.mode not in ('RGB', 'RGBA'):
            if image.mode in ('P', 'LA', 'L', '1'):
                image = image.convert('RGBA' if 'transparency' in opened.info or image.mode == 'LA' else 'RGB')
            else:
                raise ValueError('Unsupported color model: preserve original as fallback')
        width, height = image.size
        paths = {}
        dimensions = {}
        tier_encodings = {}
        reused_original = False
        output.mkdir(parents=True, exist_ok=True)
        for edge in SIZES:
            quality = QUALITY[edge]
            tier_encoding = f'q{quality}'
            rel = f'images/{sha}-{edge}-{tier_encoding}.webp'
            target = output / Path(rel).name
            variant = image.copy()
            variant.thumbnail((edge, edge), Image.Resampling.LANCZOS)
            options = {'format': 'WEBP', 'method': 6, 'lossless': False, 'quality': quality, 'exact': True}
            if icc:
                options['icc_profile'] = icc
            # Only output complete files; preserve orientation, ICC and transparency handling.
            encoded = io.BytesIO()
            variant.save(encoded, **options)
            # Reuse the *actual original URL*, not an image copied into this repository.
            # Phase 1 accepts an absolute .webp URL on the same Raw GitHub origin.
            can_reuse = (edge == 1280 and opened.format == 'WEBP' and
                         max(width, height) <= edge and source_url is not None and
                         source_url.endswith('.webp') and len(data) <= len(encoded.getvalue()))
            if can_reuse:
                rel = source_url
                tier_encoding = 'original'
                dimensions[str(edge)] = {'width': width, 'height': height}
                reused_original = True
            else:
                if not target.exists():
                    with tempfile.NamedTemporaryFile('wb', dir=output, delete=False) as temporary:
                        temporary.write(encoded.getvalue())
                        temporary_name = temporary.name
                    os.replace(temporary_name, target)
                with Image.open(target) as actual:
                    dimensions[str(edge)] = {'width': actual.width, 'height': actual.height}
            paths[str(edge)] = rel
            tier_encodings[str(edge)] = tier_encoding
        return {'sourceSha256': sha, 'width': width, 'height': height, 'sizes': paths,
                'dimensions': dimensions, 'encoding': ENCODING, 'tierEncodings': tier_encodings,
                'reusedOriginal': reused_original}
