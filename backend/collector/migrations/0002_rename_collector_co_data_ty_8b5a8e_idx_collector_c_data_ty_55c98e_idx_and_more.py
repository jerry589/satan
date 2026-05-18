
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('collector', '0001_initial'),
    ]

    operations = [
        migrations.RenameIndex(
            model_name='collecteddata',
            new_name='collector_c_data_ty_55c98e_idx',
            old_name='collector_co_data_ty_8b5a8e_idx',
        ),
        migrations.RenameIndex(
            model_name='collecteddata',
            new_name='collector_c_target_d0c6be_idx',
            old_name='collector_co_target_3ce55a_idx',
        ),
        migrations.RenameIndex(
            model_name='collecteddata',
            new_name='collector_c_created_967f69_idx',
            old_name='collector_co_created_7fbbcf_idx',
        ),
        migrations.RenameIndex(
            model_name='dataaccesslog',
            new_name='collector_d_action_d98867_idx',
            old_name='collector_da_action_0f7da0_idx',
        ),
        migrations.RenameIndex(
            model_name='dataaccesslog',
            new_name='collector_d_data_ty_5740a6_idx',
            old_name='collector_da_data_ty_617df0_idx',
        ),
        migrations.RenameIndex(
            model_name='dataaccesslog',
            new_name='collector_d_data_id_ce5ce8_idx',
            old_name='collector_da_data_id_49d71a_idx',
        ),
        migrations.RenameIndex(
            model_name='dataaccesslog',
            new_name='collector_d_user_id_f11cd7_idx',
            old_name='collector_da_user_i_5e9eb6_idx',
        ),
    ]
