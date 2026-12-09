"""
MOD-01 parte 3a: cada imagen que el sitio ya usa (Section, Service, GalleryItem)
queda referenciada desde un MediaAsset del pool de su tenant.

- Un asset por (client, public_id): filas del mismo tenant con la misma imagen
  lo comparten; tenants distintos tienen cada uno el suyo.
- Los assets creados aquí llevan legacy_import=True (no cuentan en el cupo).
- Copia el MISMO valor del campo viejo, sin reinterpretarlo.
- Idempotente. La reversa borra los assets importados y limpia las referencias;
  nunca llama a Cloudinary (usa modelos históricos, sin señales).
"""
import logging

from django.db import migrations

logger = logging.getLogger(__name__)

# (modelo, campo viejo, campo de referencia)
TARGETS = (
    ('Section', 'image', 'image_media'),
    ('Section', 'background_image', 'background_media'),
    ('Service', 'image', 'image_media'),
    ('GalleryItem', 'image', 'media'),
)


def migrate_forward(apps, schema_editor):
    MediaAsset = apps.get_model('website', 'MediaAsset')
    cache = {}  # (client_id, public_id) -> asset
    skipped = 0
    created = 0

    for model_name, old_field, ref_field in TARGETS:
        Model = apps.get_model('website', model_name)
        for row in Model.objects.all().iterator():
            raw = getattr(row, old_field)
            key_value = str(raw) if raw else ''
            if not key_value:
                skipped += 1
                continue
            key = (row.client_id, key_value)
            asset = cache.get(key)
            if asset is None:
                for candidate in MediaAsset.objects.filter(
                    client_id=row.client_id, kind='image'
                ):
                    if str(candidate.image) == key_value:
                        asset = candidate
                        break
                if asset is None:
                    asset = MediaAsset.objects.create(
                        client_id=row.client_id, kind='image', image=raw,
                        is_active=True, legacy_import=True,
                    )
                    created += 1
                cache[key] = asset
            if getattr(row, ref_field + '_id') != asset.pk:
                setattr(row, ref_field + '_id', asset.pk)
                row.save(update_fields=[ref_field])

    logger.info(
        'MOD-01 3a: %s assets importados, %s filas sin imagen saltadas', created, skipped
    )


def migrate_backward(apps, schema_editor):
    MediaAsset = apps.get_model('website', 'MediaAsset')
    for model_name, _old, ref_field in TARGETS:
        Model = apps.get_model('website', model_name)
        Model.objects.filter(
            **{ref_field + '__legacy_import': True}
        ).update(**{ref_field: None})
    MediaAsset.objects.filter(legacy_import=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('website', '0027_media_pool_refs'),
    ]

    operations = [
        migrations.RunPython(migrate_forward, migrate_backward),
    ]
