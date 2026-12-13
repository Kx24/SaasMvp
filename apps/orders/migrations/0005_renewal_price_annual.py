# BIZ-02: renovación anual por plan (cuotas / pago único).
from decimal import Decimal

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0004_remove_plan_max_pages'),
    ]

    operations = [
        migrations.RenameField(
            model_name='plan',
            old_name='renewal_price',
            new_name='renewal_price_installments',
        ),
        migrations.AlterField(
            model_name='plan',
            name='renewal_price_installments',
            field=models.DecimalField(
                decimal_places=0, default=Decimal('0'), max_digits=10,
                validators=[django.core.validators.MinValueValidator(Decimal('0'))],
                help_text='Renovación anual en 2 o 3 cuotas manuales (CLP/año)',
            ),
        ),
        migrations.AddField(
            model_name='plan',
            name='renewal_price_upfront',
            field=models.DecimalField(
                decimal_places=0, default=Decimal('0'), max_digits=10,
                validators=[django.core.validators.MinValueValidator(Decimal('0'))],
                help_text='Renovación anual en un solo pago, con descuento (CLP/año)',
            ),
        ),
    ]
