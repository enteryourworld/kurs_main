from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


WORK_TYPE_NAMES = {
    'course_bachelor': 'Курсовая работа (бакалавриат)',
    'course_project_bachelor': 'Курсовой проект (бакалавриат)',
    'course_master': 'Курсовая работа (магистратура)',
    'vkr_bachelor': 'Выпускная квалификационная работа (бакалавриат)',
    'vkr_master': 'Выпускная квалификационная работа (магистратура)',
    'other': 'Другое',
}


def seed_and_move_statement_data(apps, schema_editor):
    Program = apps.get_model('application', 'Program')
    StudyGroup = apps.get_model('application', 'StudyGroup')
    WorkType = apps.get_model('application', 'WorkType')
    Status = apps.get_model('application', 'Status')
    Student = apps.get_model('application', 'Student')
    ApprovalRoute = apps.get_model('application', 'ApprovalRoute')
    DocumentVersion = apps.get_model('application', 'DocumentVersion')
    Statement = apps.get_model('application', 'Statement')

    for code in ['01.03.02', '02.03.02', '09.03.03']:
        Program.objects.get_or_create(program_code=code, program_name=code)

    for name in WORK_TYPE_NAMES.values():
        WorkType.objects.get_or_create(work_type_name=name)

    for name in ['На рассмотрении', 'Согласовано', 'Отклонено']:
        Status.objects.get_or_create(status_name=name)

    route, _ = ApprovalRoute.objects.get_or_create(route_name='Базовый маршрут', defaults={'is_active': True})

    for statement in Statement.objects.all():
        program, _ = Program.objects.get_or_create(
            program_code=statement.direction,
            defaults={'program_name': statement.direction},
        )
        group, _ = StudyGroup.objects.get_or_create(group_name=statement.group)
        student, _ = Student.objects.get_or_create(
            fio=statement.fullname,
            group=group,
            program=program,
            defaults={'education_basis': statement.form_of_education or 'budget'},
        )
        work_type_name = WORK_TYPE_NAMES.get(statement.work_type_old, statement.work_type_old)
        work_type, _ = WorkType.objects.get_or_create(work_type_name=work_type_name)
        status_name = 'Согласовано' if statement.approved == 'yes' else 'На рассмотрении'
        status, _ = Status.objects.get_or_create(status_name=status_name)

        statement.student = student
        statement.work_type = work_type
        statement.status = status
        statement.route = route
        statement.save(update_fields=['student', 'work_type', 'status', 'route'])

        DocumentVersion.objects.get_or_create(
            document=statement,
            version_no=1,
            defaults={
                'snapshot_topic': statement.topic,
                'snapshot_status': status,
                'changed_by': '',
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('application', '0006_statement_work_types_supervisor_postgres_ready'),
    ]

    operations = [
        migrations.CreateModel(
            name='ApprovalRoute',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('route_name', models.CharField(max_length=100, unique=True, verbose_name='Маршрут')),
                ('is_active', models.BooleanField(default=True, verbose_name='Активен')),
            ],
            options={
                'verbose_name': 'Маршрут согласования',
                'verbose_name_plural': 'Маршруты согласования',
                'db_table': 'approval_route',
            },
        ),
        migrations.CreateModel(
            name='Program',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('program_code', models.CharField(max_length=20, verbose_name='Код направления')),
                ('program_name', models.TextField(verbose_name='Название направления')),
            ],
            options={
                'verbose_name': 'Направление подготовки',
                'verbose_name_plural': 'Направления подготовки',
                'db_table': 'program',
                'ordering': ['program_code'],
            },
        ),
        migrations.CreateModel(
            name='Status',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status_name', models.CharField(max_length=50, unique=True, verbose_name='Статус')),
            ],
            options={
                'verbose_name': 'Статус',
                'verbose_name_plural': 'Статусы',
                'db_table': 'status',
                'ordering': ['status_name'],
            },
        ),
        migrations.CreateModel(
            name='StudyGroup',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('group_name', models.CharField(max_length=50, unique=True, verbose_name='Группа')),
            ],
            options={
                'verbose_name': 'Группа',
                'verbose_name_plural': 'Группы',
                'db_table': 'study_group',
                'ordering': ['group_name'],
            },
        ),
        migrations.CreateModel(
            name='WorkType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('work_type_name', models.CharField(max_length=100, unique=True, verbose_name='Вид работы')),
            ],
            options={
                'verbose_name': 'Вид работы',
                'verbose_name_plural': 'Виды работ',
                'db_table': 'work_type',
                'ordering': ['work_type_name'],
            },
        ),
        migrations.CreateModel(
            name='Student',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fio', models.CharField(max_length=100, verbose_name='ФИО студента')),
                ('education_basis', models.CharField(choices=[('budget', 'Бюджет'), ('contract', 'Договорная основа')], default='budget', max_length=16, verbose_name='Форма обучения')),
                ('group', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='students', to='application.studygroup', verbose_name='Группа')),
                ('program', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='students', to='application.program', verbose_name='Направление')),
            ],
            options={
                'verbose_name': 'Студент',
                'verbose_name_plural': 'Студенты',
                'db_table': 'student',
                'ordering': ['fio'],
            },
        ),
        migrations.CreateModel(
            name='ApprovalStep',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('step_no', models.PositiveIntegerField(verbose_name='Номер этапа')),
                ('step_name', models.CharField(max_length=100, verbose_name='Название этапа')),
                ('route', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='steps', to='application.approvalroute', verbose_name='Маршрут')),
            ],
            options={
                'verbose_name': 'Этап согласования',
                'verbose_name_plural': 'Этапы согласования',
                'db_table': 'approval_step',
                'ordering': ['route', 'step_no'],
            },
        ),
        migrations.RenameField(
            model_name='statement',
            old_name='work_type',
            new_name='work_type_old',
        ),
        migrations.AddField(
            model_name='statement',
            name='route',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='documents', to='application.approvalroute', verbose_name='Маршрут согласования'),
        ),
        migrations.AddField(
            model_name='statement',
            name='status',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.status', verbose_name='Статус'),
        ),
        migrations.AddField(
            model_name='statement',
            name='student',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.student', verbose_name='Студент'),
        ),
        migrations.AddField(
            model_name='statement',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now, verbose_name='Дата изменения'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='statement',
            name='work_type',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.worktype', verbose_name='Вид работы'),
        ),
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата события')),
                ('action_name', models.CharField(max_length=50, verbose_name='Действие')),
                ('details', models.TextField(blank=True, verbose_name='Детали')),
                ('document', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='audit_events', to='application.statement', verbose_name='Документ')),
            ],
            options={
                'verbose_name': 'Событие аудита',
                'verbose_name_plural': 'Журнал событий',
                'db_table': 'audit_log',
                'ordering': ['-event_at'],
            },
        ),
        migrations.CreateModel(
            name='DocumentVersion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('version_no', models.PositiveIntegerField(verbose_name='Номер версии')),
                ('snapshot_topic', models.TextField(verbose_name='Тема')),
                ('changed_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата изменения')),
                ('changed_by', models.CharField(blank=True, max_length=100, verbose_name='Кем изменено')),
                ('document', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='versions', to='application.statement', verbose_name='Документ')),
                ('snapshot_status', models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, to='application.status', verbose_name='Статус')),
            ],
            options={
                'verbose_name': 'Версия документа',
                'verbose_name_plural': 'Версии документов',
                'db_table': 'document_version',
                'ordering': ['document', 'version_no'],
            },
        ),
        migrations.AddConstraint(
            model_name='program',
            constraint=models.UniqueConstraint(fields=('program_code', 'program_name'), name='uq_program_code_name'),
        ),
        migrations.AddConstraint(
            model_name='student',
            constraint=models.UniqueConstraint(fields=('fio', 'group', 'program'), name='uq_student_identity'),
        ),
        migrations.AddConstraint(
            model_name='approvalstep',
            constraint=models.UniqueConstraint(fields=('route', 'step_no'), name='uq_route_step_no'),
        ),
        migrations.AddConstraint(
            model_name='documentversion',
            constraint=models.UniqueConstraint(fields=('document', 'version_no'), name='uq_document_version_no'),
        ),
        migrations.RunPython(seed_and_move_statement_data, migrations.RunPython.noop),
        migrations.RemoveField(model_name='statement', name='direction'),
        migrations.RemoveField(model_name='statement', name='form_of_education'),
        migrations.RemoveField(model_name='statement', name='fullname'),
        migrations.RemoveField(model_name='statement', name='group'),
        migrations.RemoveField(model_name='statement', name='work_type_old'),
        migrations.AlterField(
            model_name='statement',
            name='status',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.status', verbose_name='Статус'),
        ),
        migrations.AlterField(
            model_name='statement',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.student', verbose_name='Студент'),
        ),
        migrations.AlterField(
            model_name='statement',
            name='work_type',
            field=models.ForeignKey(on_delete=django.db.models.deletion.RESTRICT, related_name='documents', to='application.worktype', verbose_name='Вид работы'),
        ),
        migrations.AlterModelTable(name='statement', table='document'),
        migrations.AddIndex(model_name='student', index=models.Index(fields=['group'], name='idx_student_group')),
        migrations.AddIndex(model_name='student', index=models.Index(fields=['program'], name='idx_student_program')),
        migrations.AddIndex(model_name='statement', index=models.Index(fields=['student'], name='idx_document_student')),
        migrations.AddIndex(model_name='statement', index=models.Index(fields=['status'], name='idx_document_status')),
        migrations.AddIndex(model_name='statement', index=models.Index(fields=['work_type'], name='idx_document_work_type')),
        migrations.AddIndex(model_name='statement', index=models.Index(fields=['created_at'], name='idx_document_created_at')),
        migrations.AddIndex(model_name='documentversion', index=models.Index(fields=['document'], name='idx_docver_document')),
        migrations.AddIndex(model_name='auditlog', index=models.Index(fields=['document'], name='idx_audit_doc')),
    ]
