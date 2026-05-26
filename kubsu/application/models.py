from django.db import models
from django.http import HttpResponse
from django.urls import reverse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
import io


class StudyGroup(models.Model):
    group_name = models.CharField(max_length=50, unique=True, verbose_name='Группа')

    class Meta:
        db_table = 'study_group'
        ordering = ['group_name']
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'

    def __str__(self):
        return self.group_name


class Program(models.Model):
    program_code = models.CharField(max_length=20, verbose_name='Код направления')
    program_name = models.TextField(verbose_name='Название направления')

    class Meta:
        db_table = 'program'
        ordering = ['program_code']
        constraints = [
            models.UniqueConstraint(fields=['program_code', 'program_name'], name='uq_program_code_name'),
        ]
        verbose_name = 'Направление подготовки'
        verbose_name_plural = 'Направления подготовки'

    def __str__(self):
        return self.program_code


class WorkType(models.Model):
    work_type_name = models.CharField(max_length=100, unique=True, verbose_name='Вид работы')

    class Meta:
        db_table = 'work_type'
        ordering = ['work_type_name']
        verbose_name = 'Вид работы'
        verbose_name_plural = 'Виды работ'

    def __str__(self):
        return self.work_type_name


class Status(models.Model):
    status_name = models.CharField(max_length=50, unique=True, verbose_name='Статус')

    class Meta:
        db_table = 'status'
        ordering = ['status_name']
        verbose_name = 'Статус'
        verbose_name_plural = 'Статусы'

    def __str__(self):
        return self.status_name


class Student(models.Model):
    FUNDING_CHOICES = [
        ('budget', 'Бюджет'),
        ('contract', 'Договорная основа'),
    ]

    fio = models.CharField(max_length=100, verbose_name='ФИО студента')
    group = models.ForeignKey(StudyGroup, on_delete=models.RESTRICT, related_name='students', verbose_name='Группа')
    program = models.ForeignKey(Program, on_delete=models.RESTRICT, related_name='students', verbose_name='Направление')
    education_basis = models.CharField(
        max_length=16,
        choices=FUNDING_CHOICES,
        default='budget',
        verbose_name='Форма обучения',
    )

    class Meta:
        db_table = 'student'
        ordering = ['fio']
        constraints = [
            models.UniqueConstraint(fields=['fio', 'group', 'program'], name='uq_student_identity'),
        ]
        indexes = [
            models.Index(fields=['group'], name='idx_student_group'),
            models.Index(fields=['program'], name='idx_student_program'),
        ]
        verbose_name = 'Студент'
        verbose_name_plural = 'Студенты'

    def __str__(self):
        return f'{self.fio} ({self.group})'


class ApprovalRoute(models.Model):
    route_name = models.CharField(max_length=100, unique=True, verbose_name='Маршрут')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        db_table = 'approval_route'
        verbose_name = 'Маршрут согласования'
        verbose_name_plural = 'Маршруты согласования'

    def __str__(self):
        return self.route_name


class ApprovalStep(models.Model):
    route = models.ForeignKey(ApprovalRoute, on_delete=models.CASCADE, related_name='steps', verbose_name='Маршрут')
    step_no = models.PositiveIntegerField(verbose_name='Номер этапа')
    step_name = models.CharField(max_length=100, verbose_name='Название этапа')

    class Meta:
        db_table = 'approval_step'
        ordering = ['route', 'step_no']
        constraints = [
            models.UniqueConstraint(fields=['route', 'step_no'], name='uq_route_step_no'),
        ]
        verbose_name = 'Этап согласования'
        verbose_name_plural = 'Этапы согласования'

    def __str__(self):
        return f'{self.route}: {self.step_no}. {self.step_name}'


class Statement(models.Model):
    YES_NO_CHOICES = [
        ('yes', 'Да'),
        ('no', 'Нет'),
    ]

    student = models.ForeignKey(Student, on_delete=models.RESTRICT, related_name='documents', verbose_name='Студент')
    work_type = models.ForeignKey(WorkType, on_delete=models.RESTRICT, related_name='documents', verbose_name='Вид работы')
    status = models.ForeignKey(Status, on_delete=models.RESTRICT, related_name='documents', verbose_name='Статус')
    route = models.ForeignKey(
        ApprovalRoute,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        verbose_name='Маршрут согласования',
    )
    other_work_type = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Другой тип работы',
        help_text='Укажите ваш тип работы',
    )
    supervisor_fullname = models.CharField(max_length=100, verbose_name='ФИО научного руководителя')
    supervisor_degree = models.CharField(max_length=100, verbose_name='Ученая степень научного руководителя')
    supervisor_position = models.CharField(max_length=100, verbose_name='Должность научного руководителя')
    topic = models.CharField(max_length=200, verbose_name='Тема работы')
    approved = models.CharField(
        max_length=3,
        choices=YES_NO_CHOICES,
        default='no',
        verbose_name='Согласовано с руководителем',
    )
    statement = models.CharField(
        max_length=3,
        choices=YES_NO_CHOICES,
        default='no',
        verbose_name='Наличие заявления',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата изменения')

    class Meta:
        db_table = 'document'
        verbose_name = 'Заявление'
        verbose_name_plural = 'Заявления'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['student'], name='idx_document_student'),
            models.Index(fields=['status'], name='idx_document_status'),
            models.Index(fields=['work_type'], name='idx_document_work_type'),
            models.Index(fields=['created_at'], name='idx_document_created_at'),
        ]

    def __str__(self):
        return f'{self.fullname} ({self.group}) - {self.get_effective_work_type()}'

    @property
    def fullname(self):
        return self.student.fio

    @property
    def group(self):
        return self.student.group.group_name

    @property
    def direction(self):
        return self.student.program_id

    @property
    def form_of_education(self):
        return self.student.education_basis

    def get_absolute_url(self):
        return reverse('teacher_dashboard')

    def get_direction_display(self):
        return self.student.program.program_code

    def get_form_of_education_display(self):
        return self.student.get_education_basis_display()

    def get_effective_work_type(self):
        if self.work_type.work_type_name == 'Другое' and self.other_work_type:
            return self.other_work_type
        return self.work_type.work_type_name

    def get_work_type_display(self):
        return self.get_effective_work_type()

    def get_supervisor_display(self):
        return ', '.join(
            part for part in [
                self.supervisor_degree,
                self.supervisor_position,
                self.supervisor_fullname,
            ] if part
        )

    @classmethod
    def export_to_excel(cls, queryset=None):
        """Экспорт заявлений в Excel."""
        if queryset is None:
            queryset = cls.objects.select_related(
                'student',
                'student__group',
                'student__program',
                'work_type',
                'status',
            ).order_by('id')

        wb = Workbook()
        ws = wb.active
        ws.title = 'Заявления студентов'

        headers = [
            '№',
            'Направление',
            'ФИО',
            'Ученая степень',
            'Должность',
            'Научный руководитель',
            'Тема работы',
            'Вид работы',
            'Статус',
            'Согласовано',
            'Наличие заявления',
            'Группа',
            'Форма обучения',
        ]

        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        for row, statement in enumerate(queryset, 2):
            ws.cell(row=row, column=1, value=row - 1)
            ws.cell(row=row, column=2, value=statement.get_direction_display())
            ws.cell(row=row, column=3, value=statement.fullname)
            ws.cell(row=row, column=4, value=statement.supervisor_degree)
            ws.cell(row=row, column=5, value=statement.supervisor_position)
            ws.cell(row=row, column=6, value=statement.supervisor_fullname)
            ws.cell(row=row, column=7, value=statement.topic)
            ws.cell(row=row, column=8, value=statement.get_effective_work_type())
            ws.cell(row=row, column=9, value=statement.status.status_name)
            ws.cell(row=row, column=10, value=statement.get_approved_display())
            ws.cell(row=row, column=11, value=statement.get_statement_display())
            ws.cell(row=row, column=12, value=statement.group)
            ws.cell(row=row, column=13, value=statement.get_form_of_education_display())

        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                if cell.value and len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            ws.column_dimensions[column_letter].width = (max_length + 2) * 1.2

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    @classmethod
    def get_excel_response(cls, queryset=None, filename='заявления_студентов.xlsx'):
        buffer = cls.export_to_excel(queryset)
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class DocumentVersion(models.Model):
    document = models.ForeignKey(Statement, on_delete=models.CASCADE, related_name='versions', verbose_name='Документ')
    version_no = models.PositiveIntegerField(verbose_name='Номер версии')
    snapshot_topic = models.TextField(verbose_name='Тема')
    snapshot_status = models.ForeignKey(Status, on_delete=models.RESTRICT, verbose_name='Статус')
    changed_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата изменения')
    changed_by = models.CharField(max_length=100, blank=True, verbose_name='Кем изменено')

    class Meta:
        db_table = 'document_version'
        ordering = ['document', 'version_no']
        constraints = [
            models.UniqueConstraint(fields=['document', 'version_no'], name='uq_document_version_no'),
        ]
        indexes = [
            models.Index(fields=['document'], name='idx_docver_document'),
        ]
        verbose_name = 'Версия документа'
        verbose_name_plural = 'Версии документов'

    def __str__(self):
        return f'{self.document_id}: v{self.version_no}'


class AuditLog(models.Model):
    event_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата события')
    action_name = models.CharField(max_length=50, verbose_name='Действие')
    document = models.ForeignKey(
        Statement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_events',
        verbose_name='Документ',
    )
    details = models.TextField(blank=True, verbose_name='Детали')

    class Meta:
        db_table = 'audit_log'
        ordering = ['-event_at']
        indexes = [
            models.Index(fields=['document'], name='idx_audit_doc'),
        ]
        verbose_name = 'Событие аудита'
        verbose_name_plural = 'Журнал событий'

    def __str__(self):
        return f'{self.action_name} ({self.event_at:%d.%m.%Y %H:%M})'
