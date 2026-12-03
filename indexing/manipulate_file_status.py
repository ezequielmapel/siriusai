from dotenv import load_dotenv
import os
import yaml
import logging


load_dotenv()

CONVERTED_FILE_HISTORY= os.getenv('CONVERTED_FILE_HISTORY')
SOURCE_DOCUMENTS_PATH = os.getenv('SOURCE_DOCUMENTS_PATH')
MARKDOWN_DOCUMENTS_PATH = os.getenv('MARKDOWN_DOCUMENTS_PATH')


def open_converted_files_history():
    with open(CONVERTED_FILE_HISTORY, 'r') as file:
        return yaml.safe_load(file)

def save_converted_files_history(data):
    with open(CONVERTED_FILE_HISTORY, 'w') as file:
        yaml.dump(data, file)
        
def get_non_converted_files(original_list, key):
    newfiles = []
    converted_files = open_converted_files_history()
   
    if not converted_files[key]['files']:
        converted_files[key]['files'] = []
    
    for f in original_list:
        if f not in converted_files[key]['files']:
            newfiles.append(f)
        else:
            logging.info(f"Arquivo {f} já está convertido.")
            
    return (converted_files, newfiles)