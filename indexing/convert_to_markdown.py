from manipulate_file_status import get_non_converted_files, save_converted_files_history
from pathlib import Path

from dotenv import load_dotenv
from os.path import isfile, join

import os
import pymupdf
import logging

load_dotenv()

CONVERTED_FILE_HISTORY= os.getenv('CONVERTED_FILE_HISTORY')
SOURCE_DOCUMENTS_PATH = os.getenv('SOURCE_DOCUMENTS_PATH')
MARKDOWN_DOCUMENTS_PATH = os.getenv('MARKDOWN_DOCUMENTS_PATH')



def to_mark_down():
    logging.info("Reading files")
    onlyfiles = [f for f in os.listdir(SOURCE_DOCUMENTS_PATH) if isfile(join(SOURCE_DOCUMENTS_PATH, f))]
    
    curr, newfiles = get_non_converted_files(onlyfiles, 'converted_to_md')
    
    for file in newfiles:
        logging.info("Convertendo arquivo: %", (file))
        doc = pymupdf.open(SOURCE_DOCUMENTS_PATH + file)
        md_text = doc.to_markdown()
        new_name = (file[:len(file) - 3]) + "md"
        Path(MARKDOWN_DOCUMENTS_PATH + new_name).write_text(md_text, encoding="utf-8")
    
    curr['converted_to_md']['files'].extend(newfiles)
    save_converted_files_history(curr)
        
if __name__ == "__main__":
    to_mark_down()

    