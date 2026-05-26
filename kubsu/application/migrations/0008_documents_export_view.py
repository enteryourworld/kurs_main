from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('application', '0007_normalized_document_schema'),
    ]

    operations = [
        migrations.RunSQL(
            sql="""
            CREATE VIEW v_documents_export AS
            SELECT
              d.id AS document_id,
              s.fio AS student_fio,
              g.group_name,
              pr.program_code,
              pr.program_name,
              wt.work_type_name,
              d.other_work_type,
              d.topic,
              st.status_name,
              d.approved,
              d.statement,
              d.created_at
            FROM document d
            JOIN student s ON s.id = d.student_id
            JOIN study_group g ON g.id = s.group_id
            JOIN program pr ON pr.id = s.program_id
            JOIN work_type wt ON wt.id = d.work_type_id
            JOIN status st ON st.id = d.status_id;
            """,
            reverse_sql="DROP VIEW IF EXISTS v_documents_export;",
        ),
    ]
