import pandas as pd
import numpy as np
from datetime import datetime
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from .models import Certificate

def parse_certificate_excel(file_path):
    """
    Parses an Excel or CSV file containing certificate data.
    Runs comprehensive validation checks.
    If there are any validation errors across any rows, returns the errors and does NOT save.
    If everything is valid, performs a bulk insert in a transaction and returns success.
    
    Returns a dict:
    {
        'success': bool,
        'created_count': int,
        'errors': list of strings (general or row-specific errors)
    }
    """
    errors = []
    
    # 1. Read file
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
    except Exception as e:
        return {
            'success': False,
            'created_count': 0,
            'errors': [f"Failed to read file: {str(e)}"]
        }

    # 2. Check if empty
    if df.empty:
        return {
            'success': False,
            'created_count': 0,
            'errors': ["The uploaded file is empty."]
        }

    # Clean column names (strip whitespace and convert to lowercase for flexible matching)
    df.columns = [str(col).strip().lower() for col in df.columns]

    # Map possible column names to standard fields
    col_mapping = {
        'certificate_id': ['certificate id', 'certificate_id', 'cert id', 'cert_id', 'id'],
        'student_name': ['student name', 'student_name', 'name', 'full name', 'full_name'],
        'student_email': ['student email', 'student_email', 'email', 'email address', 'email_address'],
        'internship_domain': ['internship domain', 'internship_domain', 'domain', 'field', 'internship_field'],
        'start_date': ['start date', 'start_date', 'start', 'from date', 'from_date'],
        'end_date': ['end date', 'end_date', 'end', 'to date', 'to_date'],
        'grade': ['grade', 'performance', 'score', 'result']
    }

    # Identify matching columns from dataframe
    actual_mapping = {}
    for standard_field, options in col_mapping.items():
        found = False
        for option in options:
            if option in df.columns:
                actual_mapping[standard_field] = option
                found = True
                break
        if not found and standard_field not in ['student_email', 'grade']:
            # email and grade are optional
            errors.append(f"Required column for '{standard_field}' (e.g. {', '.join(options)}) not found in file.")

    if errors:
        return {
            'success': False,
            'created_count': 0,
            'errors': errors
        }

    # Clean data (replace NaN with None for optional fields)
    df = df.replace({np.nan: None})

    valid_certificates = []
    seen_ids_in_file = set()

    # 3. Row-by-row validation
    for index, row in df.iterrows():
        row_num = index + 2  # 1-indexed plus header row is row 1
        
        cert_id_val = row.get(actual_mapping['certificate_id'])
        student_name_val = row.get(actual_mapping['student_name'])
        domain_val = row.get(actual_mapping['internship_domain'])
        start_date_val = row.get(actual_mapping['start_date'])
        end_date_val = row.get(actual_mapping['end_date'])
        
        email_col = actual_mapping.get('student_email')
        email_val = row.get(email_col) if email_col else None
        
        grade_col = actual_mapping.get('grade')
        grade_val = row.get(grade_col) if grade_col else None

        # Clean string inputs
        cert_id = str(cert_id_val).strip() if cert_id_val is not None else ""
        student_name = str(student_name_val).strip() if student_name_val is not None else ""
        domain = str(domain_val).strip() if domain_val is not None else ""
        email = str(email_val).strip() if email_val is not None else None
        grade = str(grade_val).strip() if grade_val is not None else None

        # Basic presence validation
        if not cert_id:
            errors.append(f"Row {row_num}: Certificate ID is empty.")
            continue
        if not student_name:
            errors.append(f"Row {row_num} (ID: {cert_id}): Student Name is empty.")
            continue
        if not domain:
            errors.append(f"Row {row_num} (ID: {cert_id}): Internship Domain is empty.")
            continue

        # Duplicate ID check in Excel file
        if cert_id in seen_ids_in_file:
            errors.append(f"Row {row_num}: Duplicate Certificate ID '{cert_id}' found within the file itself.")
            continue
        seen_ids_in_file.add(cert_id)

        # Duplicate ID check in database
        if Certificate.objects.filter(certificate_id=cert_id).exists():
            errors.append(f"Row {row_num}: Certificate ID '{cert_id}' already exists in the database.")
            continue

        # Email validation
        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors.append(f"Row {row_num} (ID: {cert_id}): Invalid email address '{email}'.")
                continue

        # Date validation & parsing
        parsed_start_date = None
        parsed_end_date = None

        # Parse start_date
        if isinstance(start_date_val, (datetime, pd.Timestamp)):
            parsed_start_date = start_date_val.date()
        elif start_date_val:
            try:
                parsed_start_date = pd.to_datetime(start_date_val).date()
            except Exception:
                errors.append(f"Row {row_num} (ID: {cert_id}): Start date '{start_date_val}' is in an invalid format.")
                continue
        else:
            errors.append(f"Row {row_num} (ID: {cert_id}): Start date is empty.")
            continue

        # Parse end_date
        if isinstance(end_date_val, (datetime, pd.Timestamp)):
            parsed_end_date = end_date_val.date()
        elif end_date_val:
            try:
                parsed_end_date = pd.to_datetime(end_date_val).date()
            except Exception:
                errors.append(f"Row {row_num} (ID: {cert_id}): End date '{end_date_val}' is in an invalid format.")
                continue
        else:
            errors.append(f"Row {row_num} (ID: {cert_id}): End date is empty.")
            continue

        # Date comparison check
        if parsed_start_date and parsed_end_date and parsed_start_date > parsed_end_date:
            errors.append(f"Row {row_num} (ID: {cert_id}): Start date ({parsed_start_date}) cannot be after End date ({parsed_end_date}).")
            continue

        # Create model instance (but don't save to DB yet)
        valid_certificates.append(
            Certificate(
                certificate_id=cert_id,
                student_name=student_name,
                student_email=email,
                internship_domain=domain,
                start_date=parsed_start_date,
                end_date=parsed_end_date,
                grade=grade
            )
        )

    # 4. Save to DB if no errors
    if errors:
        return {
            'success': False,
            'created_count': 0,
            'errors': errors
        }

    try:
        with transaction.atomic():
            Certificate.objects.bulk_create(valid_certificates)
        return {
            'success': True,
            'created_count': len(valid_certificates),
            'errors': []
        }
    except Exception as e:
        return {
            'success': False,
            'created_count': 0,
            'errors': [f"Database error during bulk insert: {str(e)}"]
        }
