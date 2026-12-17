"""Resumable, verified migration of local or legacy S3 attachments to Cloudinary."""
import argparse
import hashlib
import logging

from app.assets import storage
from app.business import Document
from app.core import Session

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
log = logging.getLogger('asset-migration')


def migrate(apply=False):
    with Session() as session:
        candidates = session.query(Document.id).filter(
            Document.deleted.is_(False), Document.provider != 'cloudinary'
        ).order_by(Document.id).all()
        ids = [row[0] for row in candidates]
    log.info('%s %d attachment records need migration', 'Applying to' if apply else 'Dry run found', len(ids))
    if not apply:
        log.info('No data changed. Rerun with --apply after backups and Cloudinary credentials are configured.')
        return 0

    failures = 0
    for doc_id in ids:
        try:
            with Session() as session:
                doc = session.get(Document, doc_id)
                if doc is None or doc.deleted or doc.provider == 'cloudinary':
                    continue
                original_provider, key = doc.provider, doc.path
                with storage(key, 'get', provider=original_provider) as source:
                    content = source.read()
                if not content:
                    raise ValueError('source object is empty')
                expected = hashlib.sha256(content).hexdigest()
                result = storage(key, 'put', content, provider='cloudinary', overwrite=True)
                with storage(key, 'get', provider='cloudinary') as verified:
                    restored = verified.read()
                if hashlib.sha256(restored).hexdigest() != expected:
                    raise ValueError('Cloudinary byte-integrity verification failed')
                doc.provider = 'cloudinary'
                doc.size = len(content)
                doc.asset_id = result.get('asset_id')
                doc.public_id = result.get('public_id')
                doc.resource_type = result.get('resource_type')
                doc.delivery_type = result.get('type')
                session.commit()
                log.info('Migrated attachment record %s from %s (%d bytes)', doc_id, original_provider, len(content))
        except Exception as exc:
            failures += 1
            log.error('Attachment record %s failed: %s', doc_id, type(exc).__name__)
    log.info('Migration finished: %d succeeded, %d failed', len(ids) - failures, failures)
    return 1 if failures else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Upload, verify and update database metadata')
    raise SystemExit(migrate(parser.parse_args().apply))
