import requests
import re
import json
import psycopg2
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

EMPLOYER_NAME = os.getenv('EMPLOYER_NAME')
EMPLOYER_EMAIL = os.getenv('EMPLOYER_EMAIL')

def get_docuseal_key():
    with open('./docuseal_credentials.json') as json_file:
        data = json.load(json_file)
        docuseal_auth_token = data['docuseal_auth_token']
        docuseal_template_id = data['docuseal_template_id']
    return docuseal_auth_token, docuseal_template_id
    
def send_to_docuseal(employee_name, employee_role, employee_email):
    docuseal_auth_token, docuseal_template_id = get_docuseal_key()
    submitter1 = {
        'name': employee_name,
        'email': employee_email,
        'role': 'First Party',
        'values': {
            'Employee Full Name': employee_name,
            'Employee Role': employee_role,
            'Employee Signature': '',
            'EmployeeDate': ''
        },
        'fields': [
            {'name': 'Employee Full Name', 'readonly': True},
            {'name': 'Employee Role', 'readonly': True},
            {'name': 'Employee Signature', 'readonly': False},
            {'name': 'Employee Date', 'readonly': False}
        ]
    }

    submitter2 = {
        'name': EMPLOYER_NAME,
        'email': EMPLOYER_EMAIL,
        'role': 'Second Party',
        'values': {
            'Employer Signature': '',
            'Employer Date': ''
        },
        'fields': [
            {'name': 'Employer Signature', 'readonly': False},
            {'name': 'Employer Date', 'readonly': False}
        ]
    }
    
    payload = {
        'template_id': docuseal_template_id,
        'send_email': True,
        'send_sms': False,
        'submitters': [submitter1, submitter2]
    }
    
    headers = {
        'X-Auth-Token': docuseal_auth_token,
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post(
            'https://api.docuseal.com/submissions',
            json=payload,
            headers=headers,
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            return response.json()
        else:
            raise Exception(f"DocuSeal submission failed with status {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to connect to DocuSeal API: {str(e)}")

def send_nda(employee_name, employee_role, employee_email):
    try:
        docuseal_response = send_to_docuseal(employee_name, employee_role, employee_email)
        
        if docuseal_response and len(docuseal_response) > 0:
            submission_data = docuseal_response[0]
            submission_id = submission_data['submission_id']
            unsigned_link = submission_data['embed_src']
            
            print(f"SUCCESS: Document signing request created and submission ID saved")
            print(f"SUBMISSION ID: {submission_id}")
            print(f"SIGNING LINK: {unsigned_link}")
            print(f"EMPLOYEE NAME: {employee_name}")
            print(f"STATUS: Document sent for signing")
            return True
            
        else:
            print("ERROR: DocuSeal submission failed - no response data")
            return False
            
    except ValueError as e:
        print(f"ERROR: ValueError - {str(e)}")
        return False
    except Exception as e:
        print(f"ERROR: Internal server error - {str(e)}")
        return False

if __name__ == '__main__':
    try:
        employee_name = input("Enter new employee's name:")
        employee_role = input("Enter new employee's role:")
        employee_email = input("Enter new employee's email:")
        success = send_nda(employee_name, employee_role, employee_email)
        
        if success:
            print("Script completed successfully")
            exit(0)
        else:
            print("Script failed")
            exit(1)
            
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON input - {str(e)}")
        exit(1)
    except IndexError:
        print("ERROR: No JSON argument provided")
        exit(1)
    except Exception as e:
        print(f"ERROR: Unexpected error - {str(e)}")
        exit(1)