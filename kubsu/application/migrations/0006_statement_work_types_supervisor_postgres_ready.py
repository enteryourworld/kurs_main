from django.db import migrations, models


def normalize_existing_values(apps, schema_editor):
    Statement = apps.get_model('application', 'Statement')
    work_type_map = {
        'course': 'course_bachelor',
        'bachelor': 'vkr_bachelor',
        'master': 'vkr_master',
    }
    funding_map = {
        'Р±': 'budget',
        'б': 'budget',
        'budget': 'budget',
        'Рґ': 'contract',
        'д': 'contract',
        'contract': 'contract',
    }

    for statement in Statement.objects.all():
        statement.work_type = work_type_map.get(statement.work_type, statement.work_type)
        statement.form_of_education = funding_map.get(statement.form_of_education, 'budget')
        statement.save(update_fields=['work_type', 'form_of_education'])


class Migration(migrations.Migration):

    dependencies = [
        ('application', '0005_alter_statement_work_type'),
    ]

    operations = [
        migrations.RenameField(
            model_name='statement',
            old_name='head',
            new_name='supervisor_fullname',
        ),
        migrations.AlterField(
            model_name='statement',
            name='fullname',
            field=models.CharField(max_length=100, verbose_name='ФИО студента'),
        ),
        migrations.AlterField(
            model_name='statement',
            name='supervisor_fullname',
            field=models.CharField(max_length=100, verbose_name='ФИО научного руководителя'),
        ),
        migrations.AlterField(
            model_name='statement',
            name='work_type',
            field=models.CharField(
                choices=[
                    ('course_bachelor', 'Курсовая работа (бакалавриат)'),
                    ('course_project_bachelor', 'Курсовой проект (бакалавриат)'),
                    ('course_master', 'Курсовая работа (магистратура)'),
                    ('vkr_bachelor', 'Выпускная квалификационная работа (бакалавриат)'),
                    ('vkr_master', 'Выпускная квалификационная работа (магистратура)'),
                    ('other', 'Другое'),
                ],
                default='course_bachelor',
                max_length=32,
                verbose_name='Тип работы',
            ),
        ),
        migrations.AddField(
            model_name='statement',
            name='other_work_type',
            field=models.CharField(
                blank=True,
                default='',
                help_text='Укажите ваш тип работы',
                max_length=150,
                verbose_name='Другой тип работы',
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='statement',
            name='supervisor_degree',
            field=models.CharField(default='', max_length=100, verbose_name='Ученая степень научного руководителя'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='statement',
            name='supervisor_position',
            field=models.CharField(default='', max_length=100, verbose_name='Должность научного руководителя'),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='statement',
            name='form_of_education',
            field=models.CharField(
                choices=[('budget', 'Бюджет'), ('contract', 'Договорная основа')],
                max_length=16,
                verbose_name='Форма обучения',
            ),
        ),
        migrations.RunPython(normalize_existing_values, migrations.RunPython.noop),
    ]
