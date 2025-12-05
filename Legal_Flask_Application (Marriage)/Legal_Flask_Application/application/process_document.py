import os
import json
import srt
import docx
import time
import re
import pdfplumber
from typing import List, Dict 
# from langchain_ollama import OllamaEmbeddings
from langchain_community.embeddings import OllamaEmbeddings
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
import pickle
from pathlib import Path

BASE_DIR = Path(r"C:\Users\user\Downloads\VirtualLogic_Ee\Legal\Output_Docs\127 (5 pages)")

def resolve_txt_path(doc_title: str) -> Path | None:
    if not isinstance(doc_title, str):
        return None

    # strip spaces and trailing dots
    name = doc_title.strip().rstrip(".")

    # if it doesn't already end with .txt, add it
    if not name.lower().endswith(".txt"):
        name = name + ".txt"

    path = BASE_DIR / name
    return path if path.exists() else None

# Configuration dictionary for the project (Changeable based your requirement)
def read_docx_file(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])

def read_pdf_file(file_path):
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist or is not a file.")
    
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def read_text_file(file_path):
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist or is not a file.")
    
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def read_srt_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        subs = list(srt.parse(file.read()))
        return "\n".join([sub.content for sub in subs])

def read_json_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
        return json.dumps(data, indent=4)

def get_text_chunks(text):
    text_splitter = CharacterTextSplitter(
        separator="\n",
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    chunks = text_splitter.split_text(text)
    return chunks

def get_vectorstore(text_chunks):
    embeddings = OllamaEmbeddings(model="nomic-embed-text:latest")
    vectorstore = FAISS.from_documents(text_chunks, embeddings)
    return vectorstore

def add_source_and_keywords(paragraphs: List[str], filename: str) -> List[Document]:
    paragraphs_with_meta = []
    for paragraph in paragraphs:
        content = f"Source: {filename}\nContent:{paragraph}"
        paragraphs_with_meta.append(Document(page_content=content, metadata={"source": filename}))
    return paragraphs_with_meta

def save_paragraphs_to_file(paragraphs: List[Document], output_file: str):
    with open(output_file, 'a', encoding='utf-8') as file:
        for paragraph in paragraphs:
            file.write(paragraph.page_content + '\n\n')

def embedding_process(filename,content, output_file: str, processed_docs: dict):
    
    if content!="":
        chunks = get_text_chunks(content)
        paragraphs_with_meta = add_source_and_keywords(chunks, filename)

        # try:
        #     save_paragraphs_to_file(paragraphs_with_meta, output_file)
        #     print(f"Paragraphs have been saved to {output_file}")
        # except Exception as e:
        #     print(f"Error saving paragraphs to file {output_file}: {e}")
        
        # embeddings = [OllamaEmbeddings(model="nomic-embed-text:latest").embed_query(paragraph.page_content) for paragraph in paragraphs_with_meta]

        # processed_docs[filename] = {
        #     'embeddings': embeddings, 
        #     'paragraphs': paragraphs_with_meta
        # }

        vectorstore = get_vectorstore(paragraphs_with_meta)

        processed_docs[filename] = {
            'vectorstore': vectorstore,
            'paragraphs': paragraphs_with_meta
        }
    else:
        print(f"The content in {filename} is empty becasue of file type!!!")

def check_existing_documents(pkl_file: str) -> List[str]:
    if os.path.exists(pkl_file):
        with open(pkl_file, 'rb') as f:
            processed_docs = pickle.load(f)
        return list(processed_docs.keys())
    else:
        return []
    
def process_file(file_path: str):
    filename = os.path.basename(file_path)\

    if filename.endswith('.docx'):
        content=read_docx_file(file_path)
    elif filename.endswith('.pdf'):
        content=read_pdf_file(file_path)
    elif filename.endswith('.txt'):
        content=read_text_file(file_path)
    elif filename.endswith('.srt'):
        content=read_srt_file(file_path)
    elif filename.endswith('.json'):
        content=read_json_file(file_path)
    else:
        content=""
        print("Please use correct file type!!!")

    return content

def process_folder_to_pkl(pkl_file_name,folder_path):

    output_file = "output_paragraphs.txt"

    current_dir = os.path.dirname(os.path.abspath(__file__))
    main_folder=os.path.dirname(current_dir)
    pkl_folder = os.path.join(main_folder, 'PKL_File')

    new_pkl_file_name=pkl_file_name+".pkl"

    pkl_file_path = os.path.join(pkl_folder, new_pkl_file_name)

    processed_docs = {}

    total_start_time = time.time()
    print(f"Starting to process text files in {folder_path}")

    for filename in os.listdir(folder_path):
        if filename:
            file_start_time = time.time()
            print(f"Processing {filename}")
            file_path = os.path.join(folder_path, filename)
            content=process_file(file_path)
            embedding_process(filename,content,output_file,processed_docs)
            
            file_end_time = time.time()
            file_duration = file_end_time - file_start_time
            print(f"Finished processing {filename} in {file_duration:.2f} seconds")
        
    total_end_time = time.time()
    total_duration = total_end_time - total_start_time
    print(f"Total processing time: {total_duration:.2f} seconds")
    print(f"Processed {len(processed_docs)} documents")
    
    with open(pkl_file_path, 'wb') as f:
        pickle.dump(processed_docs, f)
    print(f"Results saved to {pkl_file_path}")

# if __name__ == "__main__":
#     process_folder_to_pkl("Hi",r"C:\Users\user\Downloads\Testing_Folder")