import io
from urllib.parse import quote

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from .forms import StatementEditForm, StatementForm, get_status_for_approved
from .models import AuditLog, Program, Statement, Status, Student, StudyGroup, WorkType


def student_form(request):
    """Страница для студентов."""
    if request.method == 'POST':
        form = StatementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Заявление успешно отправлено.')
            return redirect('student_form')
        messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = StatementForm()

    return render(request, 'student_form.html', {'form': form})


def teacher_dashboard(request):
    """Страница для преподавателей."""
    statements = Statement.objects.select_related(
        'student',
        'student__group',
        'student__program',
        'work_type',
        'status',
    ).order_by('-created_at')

    total_count = statements.count()
    approved_count = statements.filter(approved='yes').count()
    statement_count = statements.filter(statement='yes').count()

    return render(request, 'teacher_dashboard.html', {
        'statements': statements,
        'total_count': total_count,
        'approved_count': approved_count,
        'statement_count': statement_count,
        'programs': Program.objects.all(),
        'groups': StudyGroup.objects.all(),
        'work_types': WorkType.objects.all(),
        'statuses': Status.objects.all(),
        'funding_choices': Student.FUNDING_CHOICES,
    })


def export_to_excel(request):
    """Экспорт данных в Excel."""
    return Statement.get_excel_response()


def delete_statement(request, statement_id):
    """Удаление заявления."""
    if request.method == 'POST':
        statement = get_object_or_404(Statement, id=statement_id)
        statement.delete()
        messages.success(request, 'Заявление успешно удалено.')
        return redirect('teacher_dashboard')

    return redirect('teacher_dashboard')


def edit_statement(request, statement_id):
    """Редактирование заявления."""
    statement = get_object_or_404(Statement, id=statement_id)

    if request.method == 'POST':
        form = StatementEditForm(request.POST, instance=statement)
        if form.is_valid():
            form.save()
            messages.success(request, 'Заявление успешно обновлено.')
            return redirect('teacher_dashboard')
        messages.error(request, 'Ошибка при обновлении заявления.')

    return redirect('teacher_dashboard')


def quick_edit_statement(request, statement_id):
    """Быстрое редактирование через AJAX."""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        statement = get_object_or_404(Statement, id=statement_id)
        field = request.POST.get('field')
        value = request.POST.get('value')

        editable_fields = [
            'program',
            'group',
            'education_basis',
            'supervisor_degree',
            'supervisor_position',
            'supervisor_fullname',
            'topic',
            'work_type',
            'other_work_type',
            'status',
            'approved',
            'statement',
        ]

        if field in editable_fields:
            if field == 'program':
                statement.student.program = Program.objects.get(id=value)
                statement.student.save(update_fields=['program'])
            elif field == 'group':
                statement.student.group = StudyGroup.objects.get(id=value)
                statement.student.save(update_fields=['group'])
            elif field == 'education_basis':
                statement.student.education_basis = value
                statement.student.save(update_fields=['education_basis'])
            elif field == 'work_type':
                statement.work_type = WorkType.objects.get(id=value)
                if statement.work_type.work_type_name != 'Другое':
                    statement.other_work_type = ''
                statement.save(update_fields=['work_type', 'other_work_type', 'updated_at'])
            elif field == 'status':
                statement.status = Status.objects.get(id=value)
                statement.save(update_fields=['status', 'updated_at'])
            else:
                setattr(statement, field, value)
                if field == 'approved':
                    statement.status = get_status_for_approved(value)
                    statement.save(update_fields=['approved', 'status', 'updated_at'])
                else:
                    statement.save(update_fields=[field, 'updated_at'])

            if field == 'work_type' and statement.work_type.work_type_name != 'Другое':
                statement.other_work_type = ''
            AuditLog.objects.create(
                action_name='quick_edit',
                document=statement,
                details=f'Изменено поле {field}',
            )
            return JsonResponse({'status': 'success', 'message': 'Данные обновлены'})

        return JsonResponse({'status': 'error', 'message': 'Неверное поле'})

    return JsonResponse({'status': 'error', 'message': 'Неверный запрос'})


def download_statement_docx(request, statement_id):
    """Скачать заявление студента в формате Word."""
    statement = get_object_or_404(Statement, id=statement_id)
    buffer = build_statement_docx(statement)
    filename = f'заявление_{statement.fullname}_{statement.group}.docx'.replace(' ', '_')

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    )
    response['Content-Disposition'] = (
        f"attachment; filename*=UTF-8''{quote(filename)}"
    )
    return response


def build_statement_docx(statement):
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(0.8)

    style = document.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(12)

    add_header_block(document, statement)
    add_spacer(document, 2)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run('ЗАЯВЛЕНИЕ')
    title_run.bold = True
    title_run.italic = True
    title_run.font.name = 'Times New Roman'
    title_run.font.size = Pt(16)

    add_spacer(document, 1)

    work_type = statement.get_effective_work_type()
    body = document.add_paragraph()
    body.alignment = WD_ALIGN_PARAGRAPH.LEFT
    body.paragraph_format.line_spacing = 1.4
    body.add_run('Прошу утвердить мне тему ')
    body.add_run(work_type).italic = True
    body.add_run(' ')
    body.add_run(statement.topic).underline = True


    add_spacer(document, 1)

    supervisor = document.add_paragraph()
    body.alignment = WD_ALIGN_PARAGRAPH.LEFT
    supervisor.paragraph_format.line_spacing = 1.4
    supervisor.add_run('Научный руководитель ')
    supervisor.add_run(statement.get_supervisor_display()).underline = True


    add_spacer(document, 2)

    date_and_sign = document.add_paragraph()
    date_and_sign.add_run('«______» ______________ 20____ г.')
    date_and_sign.add_run(' ' * 32)
    date_and_sign.add_run('________________________')

    sign_hint = document.add_paragraph()
    sign_hint.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sign_hint_run = sign_hint.add_run('подпись студента')
    sign_hint_run.font.size = Pt(9)

    add_spacer(document, 2)

    approve = document.add_paragraph()
    approve.add_run('Тема согласована ')
    approve.add_run('________________________')
    approve.add_run(' ' * 18)
    approve.add_run('________________________')

    approve_hint = document.add_paragraph()
    approve_hint.alignment = WD_ALIGN_PARAGRAPH.CENTER
    approve_hint_run = approve_hint.add_run('подпись научного руководителя                     расшифровка подписи')
    approve_hint_run.font.size = Pt(9)

    add_spacer(document, 1)

    footer = document.add_paragraph()
    footer.add_run('Заведующий кафедрой\nанализа данных и искусственного интеллекта')
    footer.add_run(' ' * 20)
    footer.add_run('А.В. Коваленко')

    date_footer = document.add_paragraph()
    date_footer.add_run('«______» ______________ 20____ года')

    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return buffer


def add_header_block(document, statement):
    header = document.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.paragraph_format.line_spacing = 1.0

    lines = [
        'Заведующему кафедрой',
        'анализа данных и',
        'искусственного интеллекта',
        'Кубанского государственного',
        'университета',
        'Коваленко Анне Владимировне',
        f'студента(ки) {statement.group} группы',
        f'направление подготовки {statement.direction}',
        statement.fullname,
    ]

    for index, line in enumerate(lines):
        run = header.add_run(line)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        if index in [5, 6]:
            run.italic = True
        if index < len(lines) - 1:
            header.add_run('\n')


def add_spacer(document, lines=1):
    for _ in range(lines):
        document.add_paragraph('')
