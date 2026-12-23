# BIZ-02: cupos desde el plan (overrides nullable) y monthly_fee -> custom_renewal_fee.
from django.db import migrations, models

DEFAULT_MAX_IMAGES = 100
DEFAULT_MAX_SERVICES = 20


def forwards(apps, schema_editor):
    Client = apps.get_model('tenants', 'Client')
    for client in Client.objects.select_related('plan'):
        values = {}
        if client.monthly_fee is not None and client.monthly_fee == 0:
            values['monthly_fee'] = None
        plan = client.plan
        if plan is not None:
            if client.max_images is not None and client.max_images <= plan.max_images:
                values['max_images'] = None
            if client.max_services is not None and client.max_services <= plan.max_services:
                values['max_services'] = None
        if values:
            Client.objects.filter(pk=client.pk).update(**values)

    # Informe (no aborta): tenants activos cuyo uso supera su cupo efectivo.
    try:
        Service = apps.get_model('website', 'Service')
        MediaAsset = apps.get_model('website', 'MediaAsset')
    except LookupError:
        return
    for client in Client.objects.select_related('plan').filter(is_active=True):
        plan = client.plan
        imgs = client.max_images if client.max_images is not None else (
            plan.max_images if plan else DEFAULT_MAX_IMAGES)
        srvs = client.max_services if client.max_services is not None else (
            plan.max_services if plan else DEFAULT_MAX_SERVICES)
        n_srv = Service.objects.filter(client=client).count()
        n_img = MediaAsset.objects.filter(
            client=client, kind='image', legacy_import=False).count()
        if n_srv > srvs:
            print(f'\n  [BIZ-02] {client.slug}: {n_srv} servicios > cupo {srvs}')
        if n_img > imgs:
            print(f'\n  [BIZ-02] {client.slug}: {n_img} imágenes > cupo {imgs}')


def backwards(apps, schema_editor):
    Client = apps.get_model('tenants', 'Client')
    for client in Client.objects.select_related('plan'):
        plan = client.plan
        values = {}
        if client.monthly_fee is None:
            values['monthly_fee'] = 0
        if client.max_images is None:
            values['max_images'] = plan.max_images if plan else DEFAULT_MAX_IMAGES
        if client.max_services is None:
            values['max_services'] = plan.max_services if plan else DEFAULT_MAX_SERVICES
        if values:
            Client.objects.filter(pk=client.pk).update(**values)


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0035_client_plan_fk_final'),
        ('orders', '0005_renewal_price_annual'),
        ('website', '0028_media_pool_data'),
    ]

    operations = [
        migrations.AlterField(
            model_name='client', name='monthly_fee',
            field=models.DecimalField(
                max_digits=10, decimal_places=2, null=True, blank=True, default=None,
                help_text='Renovación pactada con el cliente. Vacío = usa el valor del plan'),
        ),
        migrations.AlterField(
            model_name='client', name='max_images',
            field=models.IntegerField(
                null=True, blank=True, default=None,
                help_text='Vacío = usa el valor del plan'),
        ),
        migrations.AlterField(
            model_name='client', name='max_services',
            field=models.IntegerField(
                null=True, blank=True, default=None,
                help_text='Vacío = usa el valor del plan'),
        ),
        migrations.RunPython(forwards, backwards),
        migrations.RenameField(
            model_name='client', old_name='monthly_fee', new_name='custom_renewal_fee'),
    ]
